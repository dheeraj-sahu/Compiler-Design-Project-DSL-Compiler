"""
Code Generator: Given a ProblemProfile, emits optimized C++ boilerplate.
"""
from decision import ProblemProfile

# ─────────────────────────────────────────────────────────────────────────────
# Template fragments
# ─────────────────────────────────────────────────────────────────────────────

HEADER = """\
#pragma GCC optimize("O2,unroll-loops")
#pragma GCC target("avx2,bmi,bmi2,popcnt")
#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
typedef pair<int,int> pii;
typedef pair<ll,ll> pll;
typedef vector<int> vi;
typedef vector<ll> vl;
"""

FAST_IO = """\
// ── Fast I/O ──────────────────────────────────────────────────────────────
namespace fastio {
    inline int readInt() {
        int x = 0; char c = getchar_unlocked();
        while (c < '0' || c > '9') c = getchar_unlocked();
        while (c >= '0' && c <= '9') { x = x*10+(c-'0'); c = getchar_unlocked(); }
        return x;
    }
    inline ll readLL() {
        ll x = 0; char c = getchar_unlocked();
        while (c < '0' || c > '9') c = getchar_unlocked();
        while (c >= '0' && c <= '9') { x = x*10+(c-'0'); c = getchar_unlocked(); }
        return x;
    }
    inline void writeInt(int x, char end='\\n') {
        if (x < 0) { putchar('-'); x = -x; }
        if (x > 9) writeInt(x/10, 0);
        putchar('0'+x%10);
        if (end) putchar(end);
    }
}
using fastio::readInt; using fastio::readLL; using fastio::writeInt;
"""

STANDARD_IO = """\
// ── Standard I/O (sync off) ───────────────────────────────────────────────
// (Applied at start of main)
"""

BIT_TEMPLATE = """\
// ── Binary Indexed Tree (Fenwick) ─────────────────────────────────────────
struct BIT {{
    int n;
    vector<ll> tree;
    BIT(int n) : n(n), tree(n+1, 0) {{}}
    void update(int i, ll delta) {{
        for (++i; i <= n; i += i & -i) tree[i] += delta;
    }}
    ll query(int i) {{  // prefix sum [0..i]
        ll s = 0;
        for (++i; i > 0; i -= i & -i) s += tree[i];
        return s;
    }}
    ll query(int l, int r) {{ return query(r) - (l ? query(l-1) : 0); }}
}};
"""

SEGTREE_LAZY_TEMPLATE = """\
// ── Segment Tree with Lazy Propagation ───────────────────────────────────
struct SegTree {{
    int n;
    vector<ll> tree, lazy;
    SegTree(int n) : n(n), tree(4*n, 0), lazy(4*n, 0) {{}}
    void push(int node, int l, int r) {{
        if (lazy[node]) {{
            int mid = (l+r)/2;
            tree[2*node]   += lazy[node]*(mid-l+1);
            tree[2*node+1] += lazy[node]*(r-mid);
            lazy[2*node]   += lazy[node];
            lazy[2*node+1] += lazy[node];
            lazy[node] = 0;
        }}
    }}
    void update(int node, int l, int r, int ql, int qr, ll val) {{
        if (qr < l || r < ql) return;
        if (ql <= l && r <= qr) {{ tree[node] += val*(r-l+1); lazy[node] += val; return; }}
        push(node, l, r);
        int mid = (l+r)/2;
        update(2*node, l, mid, ql, qr, val);
        update(2*node+1, mid+1, r, ql, qr, val);
        tree[node] = tree[2*node] + tree[2*node+1];
    }}
    ll query(int node, int l, int r, int ql, int qr) {{
        if (qr < l || r < ql) return 0;
        if (ql <= l && r <= qr) return tree[node];
        push(node, l, r);
        int mid = (l+r)/2;
        return query(2*node, l, mid, ql, qr) + query(2*node+1, mid+1, r, ql, qr);
    }}
    // Public wrappers
    void update(int l, int r, ll val) {{ update(1, 0, n-1, l, r, val); }}
    ll query(int l, int r) {{ return query(1, 0, n-1, l, r); }}
}};
"""

SPARSE_TABLE_TEMPLATE = """\
// ── Sparse Table (O(n log n) build, O(1) RMQ) ────────────────────────────
struct SparseTable {{
    int n, LOG;
    vector<vector<int>> table;
    vector<int> log2_;
    SparseTable() {{}}
    SparseTable(vector<int>& a) : n(a.size()), LOG(__lg(a.size())+1),
        table(LOG, vector<int>(a.size())), log2_(a.size()+1) {{
        for (int i = 2; i <= n; i++) log2_[i] = log2_[i/2]+1;
        table[0] = a;
        for (int j = 1; j < LOG; j++)
            for (int i = 0; i+(1<<j) <= n; i++)
                table[j][i] = min(table[j-1][i], table[j-1][i+(1<<(j-1))]);
    }}
    int query(int l, int r) {{  // min in [l,r]
        int k = log2_[r-l+1];
        return min(table[k][l], table[k][r-(1<<k)+1]);
    }}
}};
"""

HLD_TEMPLATE = """\
// ── Heavy-Light Decomposition ─────────────────────────────────────────────
struct HLD {{
    int n, timer = 0;
    vector<vector<{edge_type}>> adj;
    vector<int> par, depth, sz, pos, head, node_at;
    BIT bit;

    HLD(int n) : n(n), adj(n), par(n,-1), depth(n,0),
                 sz(n,1), pos(n,0), head(n,0), node_at(n,0), bit(n) {{}}

    void add_edge(int u, int v{weight_param}) {{
        adj[u].push_back({{{edge_push_u}}});
        adj[v].push_back({{{edge_push_v}}});
    }}

    void dfs(int u, int p, int d) {{
        par[u]=p; depth[u]=d;
        for (auto& e : adj[u]) {{
            int v = {get_v};
            if (v==p) continue;
            dfs(v, u, d+1);
            sz[u] += sz[v];
        }}
    }}

    void decompose(int u, int h) {{
        head[u]=h; pos[u]=timer; node_at[timer]=u; timer++;
        int heavy=-1;
        for (auto& e : adj[u]) {{
            int v = {get_v};
            if (v==par[u]) continue;
            if (heavy==-1 || sz[v]>sz[heavy]) heavy=v;
        }}
        if (heavy!=-1) decompose(heavy, h);
        for (auto& e : adj[u]) {{
            int v = {get_v};
            if (v==par[u] || v==heavy) continue;
            decompose(v, v);
        }}
    }}

    void build(int root=0) {{
        dfs(root,-1,0);
        decompose(root,root);
    }}

    void update(int u, ll val) {{ bit.update(pos[u], val); }}

    ll query_path(int u, int v) {{
        ll res=0;
        while (head[u]!=head[v]) {{
            if (depth[head[u]]<depth[head[v]]) swap(u,v);
            res += bit.query(pos[head[u]], pos[u]);
            u=par[head[u]];
        }}
        if (depth[u]>depth[v]) swap(u,v);
        res += bit.query(pos[u], pos[v]);
        return res;
    }}

    int lca(int u, int v) {{
        while (head[u]!=head[v]) {{
            if (depth[head[u]]<depth[head[v]]) swap(u,v);
            u=par[head[u]];
        }}
        return depth[u]<depth[v] ? u : v;
    }}
}};
"""

BINARY_LIFTING_TEMPLATE = """\
// ── Binary Lifting (LCA) ──────────────────────────────────────────────────
struct BinaryLifting {{
    int n, LOG;
    vector<vector<int>> up;
    vector<int> depth;
    vector<vector<int>> adj;

    BinaryLifting(int n) : n(n), LOG(__lg(n)+1),
        up(LOG, vector<int>(n,-1)), depth(n,0), adj(n) {{}}

    void add_edge(int u, int v) {{
        adj[u].push_back(v);
        adj[v].push_back(u);
    }}

    void dfs(int u, int p) {{
        up[0][u]=p;
        for (int j=1; j<LOG; j++)
            up[j][u] = (up[j-1][u]==-1) ? -1 : up[j-1][up[j-1][u]];
        for (int v : adj[u])
            if (v!=p) {{ depth[v]=depth[u]+1; dfs(v,u); }}
    }}

    void build(int root=0) {{ dfs(root,root); }}

    int lca(int u, int v) {{
        if (depth[u]<depth[v]) swap(u,v);
        int diff=depth[u]-depth[v];
        for (int j=0; j<LOG; j++) if ((diff>>j)&1) u=up[j][u];
        if (u==v) return u;
        for (int j=LOG-1; j>=0; j--)
            if (up[j][u]!=up[j][v]) {{ u=up[j][u]; v=up[j][v]; }}
        return up[0][u];
    }}

    int dist(int u, int v) {{ return depth[u]+depth[v]-2*depth[lca(u,v)]; }}
}};
"""

DSU_TEMPLATE = """\
// ── Disjoint Set Union (Union-Find) ───────────────────────────────────────
struct DSU {{
    vector<int> par, rank_;
    DSU(int n) : par(n), rank_(n,0) {{ iota(par.begin(),par.end(),0); }}
    int find(int x) {{ return par[x]==x ? x : par[x]=find(par[x]); }}
    bool unite(int x, int y) {{
        x=find(x); y=find(y);
        if (x==y) return false;
        if (rank_[x]<rank_[y]) swap(x,y);
        par[y]=x; if (rank_[x]==rank_[y]) rank_[x]++;
        return true;
    }}
    bool same(int x, int y) {{ return find(x)==find(y); }}
}};
"""

DIJKSTRA_TEMPLATE = """\
// ── Dijkstra (single-source shortest path) ────────────────────────────────
vector<ll> dijkstra(int src, int n, vector<vector<pii>>& adj) {{
    vector<ll> dist(n, LLONG_MAX);
    priority_queue<pll, vector<pll>, greater<pll>> pq;
    dist[src]=0; pq.push({{0,src}});
    while (!pq.empty()) {{
        auto [d,u] = pq.top(); pq.pop();
        if (d>dist[u]) continue;
        for (auto [v,w] : adj[u])
            if (dist[u]+w < dist[v]) {{
                dist[v]=dist[u]+w;
                pq.push({{dist[v],v}});
            }}
    }}
    return dist;
}}
"""

KOSARAJU_TEMPLATE = """\
// ── Kosaraju's SCC ────────────────────────────────────────────────────────
struct Kosaraju {{
    int n;
    vector<vector<int>> adj, radj;
    vector<bool> vis;
    vector<int> order, comp;

    Kosaraju(int n) : n(n), adj(n), radj(n), vis(n,false), comp(n,-1) {{}}
    void add_edge(int u, int v) {{ adj[u].push_back(v); radj[v].push_back(u); }}

    void dfs1(int u) {{
        vis[u]=true;
        for (int v : adj[u]) if (!vis[v]) dfs1(v);
        order.push_back(u);
    }}
    void dfs2(int u, int c) {{
        comp[u]=c;
        for (int v : radj[u]) if (comp[v]==-1) dfs2(v,c);
    }}
    int run() {{
        for (int i=0;i<n;i++) if (!vis[i]) dfs1(i);
        int c=0;
        for (int i=n-1;i>=0;i--)
            if (comp[order[i]]==-1) {{ dfs2(order[i],c); c++; }}
        return c;  // number of SCCs
    }}
}};
"""

TOPO_TEMPLATE = """\
// ── Topological Sort (Kahn's BFS) ─────────────────────────────────────────
vector<int> topoSort(int n, vector<vector<int>>& adj) {{
    vector<int> indeg(n,0);
    for (int u=0;u<n;u++) for (int v:adj[u]) indeg[v]++;
    queue<int> q;
    for (int i=0;i<n;i++) if (!indeg[i]) q.push(i);
    vector<int> order;
    while (!q.empty()) {{
        int u=q.front(); q.pop(); order.push_back(u);
        for (int v:adj[u]) if (--indeg[v]==0) q.push(v);
    }}
    return order;  // empty if cycle exists
}}
"""

BFS_GRID_TEMPLATE = """\
// ── Grid BFS helpers ──────────────────────────────────────────────────────
const int dx[] = {{0,0,1,-1}};
const int dy[] = {{1,-1,0,0}};
// Usage: bfs from (r,c):
// queue<pii> bfsq; bfsq.push({{r,c}}); dist[r][c]=0;
// while (!bfsq.empty()) {{ auto [x,y]=bfsq.front(); bfsq.pop();
//   for (int d=0;d<4;d++) {{ int nx=x+dx[d], ny=y+dy[d]; ... }} }}
"""


# ─────────────────────────────────────────────────────────────────────────────
# Main assembler
# ─────────────────────────────────────────────────────────────────────────────

class CodeGenerator:
    def __init__(self, profile: ProblemProfile, problem_name: str):
        self.p = profile
        self.name = problem_name

    def generate(self) -> str:
        parts = []
        p = self.p

        # Header comment
        parts.append(f"// Generated by CPGen — {self.name}")
        parts.append(f"// Constraints: n≤{p.n_bound:,}, q≤{p.q_bound:,}")
        parts.append("")

        # Pragmas + includes
        parts.append(HEADER)

        # I/O
        if p.fast_io:
            parts.append(FAST_IO)
        else:
            parts.append(STANDARD_IO)

        # Data structures
        if p.use_bit and not p.use_hld:
            parts.append(BIT_TEMPLATE)

        if p.use_segtree_lazy:
            parts.append(SEGTREE_LAZY_TEMPLATE)

        if p.use_sparse_table:
            parts.append(SPARSE_TABLE_TEMPLATE)

        if p.use_dsu:
            parts.append(DSU_TEMPLATE)

        if p.use_dijkstra:
            parts.append(DIJKSTRA_TEMPLATE)

        if p.use_kosaraju:
            parts.append(KOSARAJU_TEMPLATE)

        if p.use_topo:
            parts.append(TOPO_TEMPLATE)

        if p.use_bfs_grid:
            parts.append(BFS_GRID_TEMPLATE)

        if p.use_binary_lifting:
            parts.append(BINARY_LIFTING_TEMPLATE)

        if p.use_hld:
            # Need BIT first (HLD uses it)
            parts.append(BIT_TEMPLATE)
            # Format HLD with weighted/unweighted edges
            if p.tree_weighted:
                edge_type = "pair<int,int>"
                weight_param = ", int w"
                edge_push_u = "v, w"
                edge_push_v = "u, w"
                get_v = "e.first"
            else:
                edge_type = "int"
                weight_param = ""
                edge_push_u = "v"
                edge_push_v = "u"
                get_v = "e"

            parts.append(HLD_TEMPLATE.format(
                edge_type=edge_type,
                weight_param=weight_param,
                edge_push_u=edge_push_u,
                edge_push_v=edge_push_v,
                get_v=get_v
            ))

        # ── main() ───────────────────────────────────────────────────────
        parts.append("int main() {")
        if not p.fast_io:
            parts.append("    ios_base::sync_with_stdio(false);")
            parts.append("    cin.tie(nullptr);")

        parts.append("")
        parts.append(self._gen_main_body())
        parts.append("    return 0;")
        parts.append("}")

        return '\n'.join(parts)

    def _gen_main_body(self) -> str:
        lines = []
        p = self.p
        ri = "readInt()" if p.fast_io else "int_input"

        def read_int(var):
            if p.fast_io:
                return f"    int {var} = readInt();"
            else:
                return f"    int {var}; cin >> {var};"

        def read_ll(var):
            if p.fast_io:
                return f"    ll {var} = readLL();"
            else:
                return f"    ll {var}; cin >> {var};"

        # Read n, q if constrained
        if p.n_bound > 0:
            lines.append(read_int('n'))
        if p.q_bound > 0:
            lines.append(read_int('q'))
        lines.append("")

        # Array input
        if p.has_array:
            atype = 'll' if p.array_type in ('long',) else p.array_type
            lines.append(f"    // Read array {p.array_name}")
            lines.append(f"    vector<{atype}> {p.array_name}({p.array_size});")
            if p.fast_io:
                lines.append(f"    for (int i = 0; i < {p.array_size}; i++) {p.array_name}[i] = readInt();")
            else:
                lines.append(f"    for (int i = 0; i < {p.array_size}; i++) cin >> {p.array_name}[i];")
            lines.append("")

        # Tree / HLD input
        if p.has_tree and p.use_hld:
            lines.append(f"    // Build tree and HLD")
            lines.append(f"    HLD hld({p.tree_size});")
            lines.append(f"    for (int i = 0; i < {p.tree_size} - 1; i++) {{")
            if p.tree_weighted:
                lines.append(f"        int u = readInt() - 1, v = readInt() - 1, w = readInt();")
                lines.append(f"        hld.add_edge(u, v, w);")
            else:
                lines.append(f"        int u = readInt() - 1, v = readInt() - 1;")
                lines.append(f"        hld.add_edge(u, v);")
            lines.append("    }")
            lines.append("    hld.build(0);  // rooted at 0")
            lines.append("")

        elif p.has_tree and p.use_binary_lifting:
            lines.append(f"    // Build tree for LCA")
            lines.append(f"    BinaryLifting bl({p.tree_size});")
            lines.append(f"    for (int i = 0; i < {p.tree_size} - 1; i++) {{")
            lines.append(f"        int u = readInt() - 1, v = readInt() - 1;")
            lines.append(f"        bl.add_edge(u, v);")
            lines.append("    }")
            lines.append("    bl.build(0);")
            lines.append("")

        # Graph input
        if p.has_graph:
            if p.use_dijkstra:
                lines.append(f"    // Weighted graph for Dijkstra")
                lines.append(f"    int m; cin >> m;  // number of edges")
                lines.append(f"    vector<vector<pii>> gadj(n);")
                lines.append(f"    for (int i = 0; i < m; i++) {{")
                lines.append(f"        int u, v, w; cin >> u >> v >> w; u--; v--;")
                lines.append(f"        gadj[u].push_back({{v, w}});")
                if not p.graph_directed:
                    lines.append(f"        gadj[v].push_back({{u, w}});")
                lines.append("    }")
                lines.append("")
            elif p.use_kosaraju:
                lines.append(f"    // Directed graph for SCC")
                lines.append(f"    int m; cin >> m;")
                lines.append(f"    Kosaraju ks(n);")
                lines.append(f"    for (int i = 0; i < m; i++) {{")
                lines.append(f"        int u, v; cin >> u >> v; u--; v--;")
                lines.append(f"        ks.add_edge(u, v);")
                lines.append("    }")
                lines.append("")
            elif p.use_topo:
                lines.append(f"    // DAG for topological sort")
                lines.append(f"    int m; cin >> m;")
                lines.append(f"    vector<vector<int>> gadj(n);")
                lines.append(f"    for (int i = 0; i < m; i++) {{")
                lines.append(f"        int u, v; cin >> u >> v; u--; v--;")
                lines.append(f"        gadj[u].push_back(v);")
                lines.append("    }")
                lines.append("")
            elif p.use_dsu:
                lines.append(f"    // Edges for MST (Kruskal's)")
                lines.append(f"    int m; cin >> m;")
                lines.append(f"    vector<tuple<int,int,int>> edges(m);")
                lines.append(f"    for (int i = 0; i < m; i++) {{")
                lines.append(f"        int u, v, w; cin >> u >> v >> w; u--; v--;")
                lines.append(f"        edges[i] = {{w, u, v}};")
                lines.append("    }")
                lines.append("    sort(edges.begin(), edges.end());")
                lines.append("    DSU dsu(n);")
                lines.append("    ll mst_cost = 0;")
                lines.append("    for (auto [w, u, v] : edges)")
                lines.append("        if (dsu.unite(u, v)) mst_cost += w;")
                lines.append("")

        # BIT-only (array ops)
        if p.use_bit and not p.use_hld and p.has_array:
            lines.append(f"    BIT bit({p.array_size});")
            lines.append(f"    for (int i = 0; i < {p.array_size}; i++) bit.update(i, {p.array_name}[i]);")
            lines.append("")

        # Lazy seg tree
        if p.use_segtree_lazy and p.has_array:
            lines.append(f"    SegTree seg({p.array_size});")
            lines.append(f"    for (int i = 0; i < {p.array_size}; i++) seg.update(i, i, {p.array_name}[i]);")
            lines.append("")

        # Sparse table
        if p.use_sparse_table and p.has_array:
            lines.append(f"    SparseTable st({p.array_name});")
            lines.append("")

        # Grid
        if p.has_grid:
            lines.append(f"    int {p.grid_rows}, {p.grid_cols};")
            if p.fast_io:
                lines.append(f"    {p.grid_rows} = readInt(); {p.grid_cols} = readInt();")
            else:
                lines.append(f"    cin >> {p.grid_rows} >> {p.grid_cols};")
            gtype = 'char' if p.grid_type == 'char' else 'int'
            lines.append(f"    vector<string> {p.grid_name}({p.grid_rows});")
            if p.fast_io:
                lines.append(f"    for (int i = 0; i < {p.grid_rows}; i++) cin >> {p.grid_name}[i];")
            else:
                lines.append(f"    for (int i = 0; i < {p.grid_rows}; i++) cin >> {p.grid_name}[i];")
            lines.append(f"    vector<vector<int>> dist({p.grid_rows}, vector<int>({p.grid_cols}, -1));")
            lines.append("")

        # Query loop
        if p.q_bound > 0:
            lines.append("    // ── Query loop ──")
            lines.append("    for (int qi = 0; qi < q; qi++) {")

            # Generate query body stubs
            if p.use_hld:
                lines.append("        int type = readInt();")
                lines.append("        if (type == 1) {  // update")
                lines.append("            int u = readInt() - 1, val = readInt();")
                lines.append("            hld.update(u, val);")
                lines.append("        } else {  // path query")
                lines.append("            int u = readInt() - 1, v = readInt() - 1;")
                lines.append("            ll ans = hld.query_path(u, v);")
                if p.output_mode == 'per_query':
                    if p.fast_io:
                        lines.append("            writeInt((int)ans);")
                    else:
                        lines.append("            cout << ans << '\\n';")
                lines.append("        }")
            elif p.use_binary_lifting:
                lines.append("        int u = readInt() - 1, v = readInt() - 1;")
                lines.append("        int ans = bl.lca(u, v) + 1;  // 1-indexed")
                if p.output_mode == 'per_query':
                    if p.fast_io:
                        lines.append("        writeInt(ans);")
                    else:
                        lines.append("        cout << ans << '\\n';")
            elif p.use_segtree_lazy:
                lines.append("        int type = readInt();")
                lines.append("        if (type == 1) {  // range update")
                lines.append("            int l = readInt() - 1, r = readInt() - 1, val = readInt();")
                lines.append("            seg.update(l, r, val);")
                lines.append("        } else {  // range query")
                lines.append("            int l = readInt() - 1, r = readInt() - 1;")
                lines.append("            ll ans = seg.query(l, r);")
                if p.fast_io:
                    lines.append("            writeInt((int)ans);")
                else:
                    lines.append("            cout << ans << '\\n';")
                lines.append("        }")
            elif p.use_bit:
                lines.append("        int type = readInt();")
                lines.append("        if (type == 1) {  // point update")
                lines.append("            int pos = readInt() - 1, delta = readInt();")
                lines.append("            bit.update(pos, delta);")
                lines.append("        } else {  // range query")
                lines.append("            int l = readInt() - 1, r = readInt() - 1;")
                lines.append("            ll ans = bit.query(l, r);")
                if p.fast_io:
                    lines.append("            writeInt((int)ans);")
                else:
                    lines.append("            cout << ans << '\\n';")
                lines.append("        }")
            elif p.use_dijkstra:
                lines.append("        int src = readInt() - 1;")
                lines.append("        auto dist = dijkstra(src, n, gadj);")
                lines.append("        int dst = readInt() - 1;")
                lines.append("        ll ans = dist[dst] == LLONG_MAX ? -1 : dist[dst];")
                if p.fast_io:
                    lines.append("        writeInt((int)ans);")
                else:
                    lines.append("        cout << ans << '\\n';")
            else:
                lines.append("        // TODO: implement query logic")
                if p.fast_io:
                    lines.append("        int ans = 0;")
                    lines.append("        writeInt(ans);")
                else:
                    lines.append("        cout << 0 << '\\n';")

            lines.append("    }")
        else:
            # Single output
            if p.use_kosaraju:
                lines.append("    int num_scc = ks.run();")
                lines.append("    cout << num_scc << '\\n';")
            elif p.use_topo:
                lines.append("    auto order = topoSort(n, gadj);")
                lines.append("    if (order.size() < n) cout << -1 << '\\n';  // cycle")
                lines.append("    else for (int x : order) cout << x+1 << ' '; cout << '\\n';")
            elif p.use_dsu:
                lines.append("    cout << mst_cost << '\\n';")
            else:
                lines.append("    // TODO: compute and output answer")
                lines.append("    cout << 0 << '\\n';")

        return '\n'.join(lines)