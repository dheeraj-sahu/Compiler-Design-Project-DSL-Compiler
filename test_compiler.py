#!/usr/bin/env python3
"""
Test suite for CPGen compiler
Tests all pipeline stages with various examples
"""
import unittest
import tempfile
import os
from pathlib import Path

from lexer import Lexer, LexError
from parser import parse_source, ParseError
from semantic import SemanticAnalyzer
from decision import DecisionEngine
from codegen import CodeGenerator
from compiler import CompilerPipeline


class TestLexer(unittest.TestCase):
    """Test lexical analysis."""

    def test_tokenize_basic(self):
        """Test basic tokenization."""
        source = """problem "Test"
constraints:
    n <= 100
"""
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        self.assertGreater(len(tokens), 0)
        self.assertEqual(tokens[0].value, "problem")

    def test_tokenize_numbers(self):
        """Test number parsing including scientific notation."""
        source = "n <= 1e5"
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        num_tokens = [t for t in tokens if t.value == "100000"]
        self.assertEqual(len(num_tokens), 1)

    def test_tokenize_keywords(self):
        """Test keyword recognition."""
        source = """constraints input operations tree array graph weighted"""
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        # Should have multiple keyword tokens
        self.assertGreater(len(tokens), 0)


class TestParser(unittest.TestCase):
    """Test parsing."""

    def test_parse_simple_program(self):
        """Test parsing a simple program."""
        source = '''problem "Simple"

constraints:
    n <= 100

input:
    array a [n] of int

operations:
    point_update

output:
    per_query int
'''
        ast = parse_source(source)
        self.assertEqual(ast.name, "Simple")
        self.assertIsNotNone(ast.constraints)
        self.assertIsNotNone(ast.input_block)
        self.assertIsNotNone(ast.operations)

    def test_parse_tree_program(self):
        """Test parsing tree declarations."""
        source = '''problem "Tree"

constraints:
    n <= 10000

input:
    tree T of n nodes weighted rooted

operations:
    lca
    path_sum

output:
    per_query long
'''
        ast = parse_source(source)
        self.assertEqual(len(ast.input_block.decls), 1)
        self.assertEqual(ast.input_block.decls[0].name, "T")


class TestSemantic(unittest.TestCase):
    """Test semantic analysis."""

    def test_semantic_valid_tree_lca(self):
        """Test semantic analysis of tree + LCA."""
        source = '''problem "LCA"

constraints:
    n <= 100000
    q <= 1000000

input:
    tree T of n nodes

operations:
    lca

output:
    per_query int
'''
        ast = parse_source(source)
        semantic = SemanticAnalyzer(ast)
        ct, valid = semantic.analyze()
        self.assertTrue(valid)
        self.assertEqual(ct.get_bound('n'), 100000)
        self.assertEqual(ct.get_bound('q'), 1000000)

    def test_semantic_error_no_tree(self):
        """Test semantic error when LCA used without tree."""
        source = '''problem "BadLCA"

constraints:
    n <= 100

input:
    array a [n] of int

operations:
    lca

output:
    per_query int
'''
        ast = parse_source(source)
        semantic = SemanticAnalyzer(ast)
        ct, valid = semantic.analyze()
        self.assertFalse(valid)
        self.assertTrue(any(d.kind == 'error' for d in semantic.diagnostics))


class TestDecisionEngine(unittest.TestCase):
    """Test decision engine (algorithm selection)."""

    def test_decide_tree_path_sum(self):
        """Test decision for tree path_sum + point_update -> HLD."""
        source = '''problem "PathSum"

constraints:
    n <= 100000
    q <= 100000

input:
    tree T of n nodes weighted
    array a [n] of int

operations:
    path_sum
    point_update

output:
    per_query long
'''
        ast = parse_source(source)
        semantic = SemanticAnalyzer(ast)
        ct, valid = semantic.analyze()
        self.assertTrue(valid)

        decision = DecisionEngine(ast, ct)
        profile = decision.decide()
        self.assertTrue(profile.use_hld)
        self.assertTrue(profile.use_bit)
        self.assertTrue(profile.fast_io)

    def test_decide_array_bit(self):
        """Test decision for array range_query + point_update -> BIT."""
        source = '''problem "ArrayBIT"

constraints:
    n <= 200000
    q <= 200000

input:
    array a [n] of int

operations:
    range_query
    point_update

output:
    per_query long
'''
        ast = parse_source(source)
        semantic = SemanticAnalyzer(ast)
        ct, valid = semantic.analyze()

        decision = DecisionEngine(ast, ct)
        profile = decision.decide()
        self.assertTrue(profile.use_bit)
        self.assertFalse(profile.use_segtree_lazy)

    def test_decide_segtree_lazy(self):
        """Test decision for range_query + range_update -> lazy segtree."""
        source = '''problem "SegTree"

constraints:
    n <= 500000
    q <= 500000

input:
    array a [n] of int

operations:
    range_query
    range_update

output:
    per_query long
'''
        ast = parse_source(source)
        semantic = SemanticAnalyzer(ast)
        ct, valid = semantic.analyze()

        decision = DecisionEngine(ast, ct)
        profile = decision.decide()
        self.assertTrue(profile.use_segtree_lazy)

    def test_decide_fast_io(self):
        """Test fast I/O decision based on q."""
        source = '''problem "FastIO"

constraints:
    n <= 100000
    q <= 600000

input:
    array a [n] of int

operations:
    range_query

output:
    per_query int
'''
        ast = parse_source(source)
        semantic = SemanticAnalyzer(ast)
        ct, valid = semantic.analyze()

        decision = DecisionEngine(ast, ct)
        profile = decision.decide()
        self.assertTrue(profile.ultra_fast_io)


class TestCodeGenerator(unittest.TestCase):
    """Test code generation."""

    def test_generate_basic(self):
        """Test basic C++ code generation."""
        source = '''problem "Array"

constraints:
    n <= 100

input:
    array a [n] of int

operations:
    point_update

output:
    per_query int
'''
        ast = parse_source(source)
        semantic = SemanticAnalyzer(ast)
        ct, valid = semantic.analyze()

        decision = DecisionEngine(ast, ct)
        profile = decision.decide()

        codegen = CodeGenerator(profile, "Array")
        cpp = codegen.generate()

        self.assertIn("#pragma GCC optimize", cpp)
        self.assertIn("#include <bits/stdc++.h>", cpp)
        self.assertIn("int main()", cpp)
        self.assertIn("BIT", cpp)

    def test_generate_tree_hld(self):
        """Test HLD code generation for trees."""
        source = '''problem "TreePath"

constraints:
    n <= 100000
    q <= 100000

input:
    tree T of n nodes weighted

operations:
    path_sum
    point_update

output:
    per_query long
'''
        ast = parse_source(source)
        semantic = SemanticAnalyzer(ast)
        ct, valid = semantic.analyze()

        decision = DecisionEngine(ast, ct)
        profile = decision.decide()

        codegen = CodeGenerator(profile, "TreePath")
        cpp = codegen.generate()

        self.assertIn("struct HLD", cpp)
        self.assertIn("struct BIT", cpp)
        self.assertIn("hld.build", cpp)


class TestCompilerPipeline(unittest.TestCase):
    """Test end-to-end compilation."""

    def test_compile_lca(self):
        """Test full compilation of LCA program."""
        source = '''problem "LCA"

constraints:
    n <= 100000
    q <= 1000000

input:
    tree T of n nodes

operations:
    lca

output:
    per_query int
'''
        pipeline = CompilerPipeline(verbose=False)
        cpp, success = pipeline.compile(source, "LCA")

        self.assertTrue(success)
        self.assertIsNotNone(cpp)
        self.assertIn("int main()", cpp)
        self.assertIn("BinaryLifting", cpp)

    def test_compile_array_bit(self):
        """Test full compilation of array BIT program."""
        source = '''problem "ArrayBIT"

constraints:
    n <= 200000
    q <= 200000

input:
    array a [n] of int

operations:
    range_query
    point_update

output:
    per_query long
'''
        pipeline = CompilerPipeline(verbose=False)
        cpp, success = pipeline.compile(source, "ArrayBIT")

        self.assertTrue(success)
        self.assertIsNotNone(cpp)
        self.assertIn("struct BIT", cpp)

    def test_compile_error_handling(self):
        """Test error handling in compilation."""
        source = '''problem "Bad"

constraints:
    n <= 100

input:
    array a [n] of int

operations:
    lca

output:
    per_query int
'''
        pipeline = CompilerPipeline(verbose=False)
        cpp, success = pipeline.compile(source, "Bad")

        self.assertFalse(success)
        self.assertIsNone(cpp)


if __name__ == "__main__":
    unittest.main()
