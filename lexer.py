import re
from dataclasses import dataclass
from enum import Enum, auto
from typing import List

class TT(Enum):
    # Keywords
    PROBLEM = auto()
    CONSTRAINTS = auto()
    INPUT = auto()
    OPERATIONS = auto()
    OUTPUT = auto()
    GRAPH = auto()
    # Type keywords
    ARRAY = auto()
    TREE = auto()
    GRID = auto()
    STRING_TYPE = auto()
    OF = auto()
    INT = auto()
    LONG = auto()
    FLOAT = auto()
    BOOL = auto()
    CHAR = auto()
    # Modifiers
    WEIGHTED = auto()
    DIRECTED = auto()
    ROOTED = auto()
    NODES = auto()
    EDGES = auto()
    # Operations
    LCA = auto()
    PATH_SUM = auto()
    PATH_MIN = auto()
    PATH_MAX = auto()
    POINT_UPDATE = auto()
    RANGE_QUERY = auto()
    RANGE_UPDATE = auto()
    SHORTEST_PATH = auto()
    MST = auto()
    SCC = auto()
    BFS = auto()
    DFS = auto()
    TOPO_SORT = auto()
    # Output types
    PER_QUERY = auto()
    SINGLE = auto()
    # Literals / symbols
    IDENT = auto()
    NUMBER = auto()
    STRING = auto()
    COLON = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LANGLE = auto()
    RANGLE = auto()
    LEQ = auto()
    GEQ = auto()
    EQ = auto()
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()
    COMMA = auto()

@dataclass
class Token:
    type: TT
    value: str
    line: int
    col: int

    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r}, L{self.line})"

KEYWORDS = {
    'problem': TT.PROBLEM,
    'constraints': TT.CONSTRAINTS,
    'input': TT.INPUT,
    'operations': TT.OPERATIONS,
    'output': TT.OUTPUT,
    'graph': TT.GRAPH,
    'array': TT.ARRAY,
    'tree': TT.TREE,
    'grid': TT.GRID,
    'string': TT.STRING_TYPE,
    'of': TT.OF,
    'int': TT.INT,
    'long': TT.LONG,
    'float': TT.FLOAT,
    'bool': TT.BOOL,
    'char': TT.CHAR,
    'weighted': TT.WEIGHTED,
    'directed': TT.DIRECTED,
    'rooted': TT.ROOTED,
    'nodes': TT.NODES,
    'edges': TT.EDGES,
    'lca': TT.LCA,
    'path_sum': TT.PATH_SUM,
    'path_min': TT.PATH_MIN,
    'path_max': TT.PATH_MAX,
    'point_update': TT.POINT_UPDATE,
    'range_query': TT.RANGE_QUERY,
    'range_update': TT.RANGE_UPDATE,
    'shortest_path': TT.SHORTEST_PATH,
    'mst': TT.MST,
    'scc': TT.SCC,
    'bfs': TT.BFS,
    'dfs': TT.DFS,
    'topo_sort': TT.TOPO_SORT,
    'per_query': TT.PER_QUERY,
    'single': TT.SINGLE,
}

class LexError(Exception):
    def __init__(self, msg, line, col):
        super().__init__(f"LexError at L{line}:{col}: {msg}")
        self.line = line
        self.col = col

class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens: List[Token] = []
        self.indent_stack = [0]

    def error(self, msg):
        raise LexError(msg, self.line, self.col)

    def peek(self, offset=0):
        p = self.pos + offset
        return self.source[p] if p < len(self.source) else '\0'

    def advance(self):
        ch = self.source[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def match(self, ch):
        if self.peek() == ch:
            self.advance()
            return True
        return False

    def skip_comment(self):
        while self.peek() not in ('\n', '\0'):
            self.advance()

    def read_number(self):
        start = self.pos
        start_col = self.col
        while self.peek().isdigit() or self.peek() in '.eE+':
            c = self.peek()
            if c in 'eE':
                self.advance()
                if self.peek() in '+-':
                    self.advance()
            else:
                self.advance()
        raw = self.source[start:self.pos]
        # Normalize: 1e5 -> 100000
        try:
            val = int(float(raw))
            return Token(TT.NUMBER, str(val), self.line, start_col)
        except:
            return Token(TT.NUMBER, raw, self.line, start_col)

    def read_string(self):
        start_col = self.col
        self.advance()  # consume opening "
        s = []
        while self.peek() not in ('"', '\0', '\n'):
            s.append(self.advance())
        if self.peek() != '"':
            self.error("Unterminated string literal")
        self.advance()
        return Token(TT.STRING, ''.join(s), self.line, start_col)

    def read_ident_or_kw(self):
        start = self.pos
        start_col = self.col
        while self.peek().isalnum() or self.peek() == '_':
            self.advance()
        word = self.source[start:self.pos]
        tt = KEYWORDS.get(word, TT.IDENT)
        return Token(tt, word, self.line, start_col)

    def tokenize(self) -> List[Token]:
        lines = self.source.splitlines(keepends=True)
        tokens = []
        indent_stack = [0]

        for lineno, raw_line in enumerate(lines, 1):
            # Count leading spaces
            stripped = raw_line.lstrip(' ')
            indent = len(raw_line) - len(stripped)
            content = stripped.rstrip('\n').strip()

            if not content or content.startswith('#'):
                continue  # blank or comment line

            # Emit INDENT/DEDENT
            if indent > indent_stack[-1]:
                indent_stack.append(indent)
                tokens.append(Token(TT.INDENT, '', lineno, 1))
            else:
                while indent < indent_stack[-1]:
                    indent_stack.pop()
                    tokens.append(Token(TT.DEDENT, '', lineno, 1))

            # Lex the content
            pos = 0
            col = indent + 1

            def peek_c(off=0):
                p = pos + off
                return content[p] if p < len(content) else '\0'

            while pos < len(content):
                # skip whitespace
                if content[pos] == ' ':
                    pos += 1
                    col += 1
                    continue
                if content[pos] == '#':
                    break  # rest is comment

                c = content[pos]

                if c == '"':
                    # string literal
                    pos += 1
                    s = []
                    while pos < len(content) and content[pos] != '"':
                        s.append(content[pos])
                        pos += 1
                    pos += 1
                    tokens.append(Token(TT.STRING, ''.join(s), lineno, col))

                elif c.isdigit() or (c == '.' and pos+1 < len(content) and content[pos+1].isdigit()):
                    start = pos
                    while pos < len(content) and (content[pos].isdigit() or content[pos] in '.eE+-'):
                        nc = content[pos]
                        if nc in 'eE':
                            pos += 1
                            if pos < len(content) and content[pos] in '+-':
                                pos += 1
                        else:
                            pos += 1
                    raw = content[start:pos]
                    try:
                        val = int(float(raw))
                    except:
                        val = raw
                    tokens.append(Token(TT.NUMBER, str(val), lineno, col))

                elif c.isalpha() or c == '_':
                    start = pos
                    while pos < len(content) and (content[pos].isalnum() or content[pos] == '_'):
                        pos += 1
                    word = content[start:pos]
                    tt = KEYWORDS.get(word, TT.IDENT)
                    tokens.append(Token(tt, word, lineno, col))
                    col += pos - start
                    continue

                elif c == '<':
                    if pos+1 < len(content) and content[pos+1] == '=':
                        tokens.append(Token(TT.LEQ, '<=', lineno, col))
                        pos += 2; col += 2; continue
                    else:
                        tokens.append(Token(TT.LANGLE, '<', lineno, col))
                        pos += 1; col += 1; continue

                elif c == '>':
                    if pos+1 < len(content) and content[pos+1] == '=':
                        tokens.append(Token(TT.GEQ, '>=', lineno, col))
                        pos += 2; col += 2; continue
                    else:
                        tokens.append(Token(TT.RANGLE, '>', lineno, col))
                        pos += 1; col += 1; continue

                elif c == '=':
                    tokens.append(Token(TT.EQ, '=', lineno, col))
                    pos += 1; col += 1; continue

                elif c == ':':
                    tokens.append(Token(TT.COLON, ':', lineno, col))
                    pos += 1; col += 1; continue

                elif c == '[':
                    tokens.append(Token(TT.LBRACKET, '[', lineno, col))
                    pos += 1; col += 1; continue

                elif c == ']':
                    tokens.append(Token(TT.RBRACKET, ']', lineno, col))
                    pos += 1; col += 1; continue

                elif c == ',':
                    tokens.append(Token(TT.COMMA, ',', lineno, col))
                    pos += 1; col += 1; continue

                else:
                    pos += 1; col += 1
                    continue

                col = indent + pos + 1

            tokens.append(Token(TT.NEWLINE, '', lineno, col))

        # Close any open indents
        while len(indent_stack) > 1:
            indent_stack.pop()
            tokens.append(Token(TT.DEDENT, '', self.line, 1))

        tokens.append(Token(TT.EOF, '', self.line, 1))
        return tokens