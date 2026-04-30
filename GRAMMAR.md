# CPGen Language Grammar Specification

## Formal Grammar (EBNF)

### Top-Level

```ebnf
program     ::= 'problem' STRING block+

block       ::= constraints_block
              | input_block
              | operations_block
              | output_block

NEWLINE     ::= '\n'
INDENT      ::= (sequence of spaces, detected by leading spaces)
DEDENT      ::= (dedent token, auto-generated)
```

### Constraints Block

```ebnf
constraints_block ::= 'constraints' ':' NEWLINE INDENT constraint+ DEDENT

constraint ::= IDENT comparison_op NUMBER NEWLINE

comparison_op ::= '<=' | '>=' | '='

IDENT   ::= [a-zA-Z_][a-zA-Z0-9_]*
NUMBER  ::= [0-9]+ ('.' [0-9]+)? ('e' | 'E') ('+' | '-')? [0-9]+
          | [0-9]+

NOTES:
- Scientific notation is auto-converted (1e5 → 100000)
- Magnitude is auto-determined (small/medium/large/huge)
```

### Input Block

```ebnf
input_block     ::= 'input' ':' NEWLINE INDENT input_decl+ DEDENT

input_decl      ::= array_decl
                  | tree_decl
                  | graph_decl
                  | grid_decl
                  | scalar_decl
                  | NEWLINE

array_decl      ::= 'array' IDENT '[' IDENT ']' 'of' type NEWLINE

tree_decl       ::= 'tree' IDENT 'of' IDENT 'nodes' tree_modifier* NEWLINE

tree_modifier   ::= 'weighted' | 'directed' | 'rooted'

graph_decl      ::= 'graph' IDENT 'of' IDENT 'nodes' graph_edges graph_modifier* NEWLINE

graph_edges     ::= (',' IDENT 'edges')?

graph_modifier  ::= 'weighted' | 'directed'

grid_decl       ::= 'grid' IDENT '[' IDENT ']' '[' IDENT ']' grid_type? NEWLINE

grid_type       ::= 'of' type

scalar_decl     ::= type IDENT NEWLINE

type            ::= 'int' | 'long' | 'float' | 'bool' | 'char'

NOTES:
- Array size given by variable name (must be defined in constraints)
- Tree size given by variable name
- Default: tree is unweighted, undirected, rooted at node 0
- Graph: one of (nodes, edges) can be omitted if obvious
- Grid: default element type is 'char'
```

### Operations Block

```ebnf
operations_block ::= 'operations' ':' NEWLINE INDENT operation+ DEDENT

operation ::= operation_name NEWLINE

operation_name ::= 'lca'
                 | 'path_sum'
                 | 'path_min'
                 | 'path_max'
                 | 'point_update'
                 | 'range_query'
                 | 'range_update'
                 | 'shortest_path'
                 | 'mst'
                 | 'scc'
                 | 'bfs'
                 | 'dfs'
                 | 'topo_sort'

NOTES:
- Each operation declared once
- Order doesn't matter (decision engine selects DS)
- Unknown operations are silently ignored (for extensibility)
```

### Output Block

```ebnf
output_block    ::= 'output' ':' NEWLINE INDENT output_spec+ DEDENT

output_spec     ::= output_mode output_type? NEWLINE

output_mode     ::= 'per_query' | 'single'

output_type     ::= type | IDENT

NOTES:
- Default: 'per_query int'
- 'per_query' — output after each query
- 'single' — output once at end
- Type can be user-defined (e.g., 'long' for large answers)
```

## Lexical Tokens

### Keywords (Case-Insensitive)

```
problem, constraints, input, operations, output
array, tree, grid, graph
int, long, float, bool, char, string
weighted, directed, rooted, nodes, edges
of
lca, path_sum, path_min, path_max
point_update, range_query, range_update
shortest_path, mst, scc
bfs, dfs, topo_sort
per_query, single
```

### Operators

```
<=  (less-than-or-equal)
>=  (greater-than-or-equal)
=   (equals)
<   (less-than)
>   (greater-than)
,   (comma)
[   (left bracket)
]   (right bracket)
:   (colon)
```

### Literals

```
STRING   — "any text in quotes"
NUMBER   — 123, 1e5, 3.14, 1.5e-2 (auto-normalized to int)
IDENT    — variable names, [a-zA-Z_][a-zA-Z0-9_]*
```

### Special Tokens

```
NEWLINE  — end of line (\n)
INDENT   — increased indentation
DEDENT   — decreased indentation
EOF      — end of file
```

## Semantic Rules

### Constraint Validation

1. **All size variables** (n, m, etc.) referenced in input decls must appear in constraints
2. **No negative bounds** — all constraints must be positive
3. **No duplicate variable names** — all declared vars must be unique

### Input Validation

1. **Array size** must reference a constraint variable
2. **Tree size** must reference a constraint variable
3. **Graph edges** variable optional; defaults to 'm' if omitted
4. **Grid dimensions** must reference constraint variables

### Operation Validation

1. **Tree operations** require a tree in input:
   - `lca`, `path_sum`, `path_min`, `path_max` → tree must exist
   
2. **Array operations** work best with arrays:
   - `range_query`, `range_update`, `point_update` → array optional but recommended
   
3. **Graph operations** require a graph:
   - `shortest_path`, `mst`, `scc`, `topo_sort` → graph or tree must exist
   
4. **Grid operations** require a grid:
   - `bfs`, `dfs` → grid must exist

### Type Constraints

- **For arrays**: `int`, `long`, `float`, `bool`, `char`
- **For scalars**: Any of above
- **For grid elements**: Typically `char` (for character grids)
- **For output**: `int` or `long` (and user-defined types)

## Example Programs

### Minimal Valid Program

```
problem "Minimal"

constraints:
    n <= 100

input:
    array a [n] of int

operations:
    point_update

output:
    per_query int
```

### Full-Featured Program

```
problem "Full Featured"

constraints:
    n <= 100000
    m <= 200000
    q <= 500000

input:
    tree T of n nodes weighted rooted
    graph G of n nodes, m edges directed weighted
    array a [n] of long
    grid maze [n] [m] of char
    int start_node

operations:
    path_sum
    lca
    shortest_path
    bfs

output:
    per_query long
```

### Comments

Comments begin with `#` and extend to end of line:

```
problem "With Comments"

# This is a comment
constraints:
    n <= 1e5  # up to 100k nodes
    q <= 1e6  # up to 1M queries

input:
    tree T of n nodes weighted  # weighted edges

operations:
    path_sum  # tree path sum queries
    point_update

output:
    per_query long
```

## Error Handling

### Lexical Errors

- **Unterminated string**: `"missing closing quote`
- **Invalid number**: `3.14.15` (multiple decimal points)
- **Bad escape**: `\x` in string (not supported; use raw characters)

### Parse Errors

- **Missing colon**: `constraints` (should be `constraints:`)
- **Bad indentation**: Inconsistent spaces (use consistent indentation)
- **Unknown keyword**: `operationz` (typo)
- **Unexpected token**: `[[ array` (extra bracket)

### Semantic Errors

- **Undefined variable**: `array a [undefined_size] of int`
- **Duplicate name**: `array a [n] of int` and `array a [n] of long`
- **Operation mismatch**: `lca` without tree
- **Cycle in constraints**: Not checked (allow a <= b, b <= c, a <= b)

## Best Practices

1. **Use consistent indentation** — 4 spaces recommended
2. **Name variables clearly** — `n` for size, `q` for queries, `m` for edges
3. **List constraints in order** — n first, then q, then m
4. **Group related operations** — all tree ops together, then array ops
5. **Prefer explicit modifiers** — `weighted`, `directed` make intent clear
6. **Use descriptive names** — `T` for tree, `G` for graph, `grid` for grid

## Language Design Rationale

- **Python-like indentation** — familiar to most programmers
- **No curly braces** — simpler syntax, less visual clutter
- **Declarative** — describe *what* not *how*; compiler chooses algorithm
- **Constraint-centric** — problem size guides all decisions
- **Operation-driven** — operations determine data structure selection
- **Auto-typed** — types inferred from usage (int, long, etc.)

---

**Note**: This grammar is subject to change as the language evolves. See [README.md](README.md) for usage examples and [decision.py](decision.py) for algorithm selection rules.
