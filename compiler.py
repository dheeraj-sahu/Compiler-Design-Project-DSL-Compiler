#!/usr/bin/env python3
"""
CPGen - Competitive Programming DSL Compiler
Main entry point for the compiler pipeline.
"""
import sys
import argparse
import os
from pathlib import Path
from typing import Tuple, Optional

from lexer import Lexer, LexError
from parser import Parser, ParseError, parse_source
from semantic import SemanticAnalyzer, ConstraintTable
from decision import DecisionEngine
from codegen import CodeGenerator
from ast_nodes import ProgramNode, ASTPrinter


class CompilerPipeline:
    """Complete compilation pipeline from DSL to C++."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.errors = []
        self.warnings = []

    def log(self, msg: str):
        if self.verbose:
            print(f"[CPGen] {msg}")

    def error(self, msg: str):
        self.errors.append(msg)
        print(f"❌ ERROR: {msg}")

    def warn(self, msg: str):
        self.warnings.append(msg)
        print(f"⚠️  WARNING: {msg}")

    def compile(self, source: str, program_name: str = "Program") -> Tuple[Optional[str], bool]:
        """
        Compile DSL source to C++.
        Returns: (generated_cpp_code, success)
        """
        self.errors = []
        self.warnings = []

        # ──── Phase 1: Lexical Analysis ────
        self.log("Phase 1: Lexical Analysis...")
        try:
            lexer = Lexer(source)
            tokens = lexer.tokenize()
            self.log(f"  Tokenized {len(tokens)} tokens")
        except LexError as e:
            self.error(f"Lexical error: {e}")
            return None, False

        # ──── Phase 2: Parsing ────
        self.log("Phase 2: Parsing...")
        try:
            parser = Parser(tokens)
            ast = parser.parse()
            self.log(f"  AST built successfully")
        except ParseError as e:
            self.error(f"Parse error: {e}")
            return None, False

        # ──── Phase 3: Semantic Analysis ────
        self.log("Phase 3: Semantic Analysis...")
        try:
            semantic = SemanticAnalyzer(ast)
            constraint_table, is_valid = semantic.analyze()

            # Report diagnostics
            for diag in semantic.diagnostics:
                if diag.kind == 'error':
                    self.error(str(diag))
                elif diag.kind == 'warning':
                    self.warn(str(diag))
                else:
                    self.log(str(diag))

            if not is_valid:
                self.error("Semantic analysis failed - errors found")
                return None, False

            self.log(f"  Constraints validated:")
            for var, bound in constraint_table.bounds.items():
                self.log(f"    {var} ≤ {bound:,} ({constraint_table.magnitude[var]})")

        except Exception as e:
            self.error(f"Semantic analysis error: {e}")
            return None, False

        # ──── Phase 4: Decision Engine ────
        self.log("Phase 4: Decision Engine (Algorithm Selection)...")
        try:
            decision = DecisionEngine(ast, constraint_table)
            profile = decision.decide()

            self.log("  Selected data structures and algorithms:")
            for reason in profile.reasoning:
                self.log(f"    • {reason}")

        except Exception as e:
            self.error(f"Decision engine error: {e}")
            return None, False

        # ──── Phase 5: Code Generation ────
        self.log("Phase 5: Code Generation...")
        try:
            codegen = CodeGenerator(profile, program_name)
            cpp_code = codegen.generate()
            self.log(f"  Generated C++ code ({len(cpp_code)} bytes)")
        except Exception as e:
            self.error(f"Code generation error: {e}")
            return None, False

        return cpp_code, True

    def print_ast(self, source: str):
        """Print AST visualization."""
        try:
            ast = parse_source(source)
            printer = ASTPrinter()
            print(printer.print(ast))
        except Exception as e:
            print(f"Error printing AST: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="CPGen: Competitive Programming DSL Compiler",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Example usage:
  %(prog)s program.cp -o program.cpp            # Compile DSL to C++
  %(prog)s program.cp --ast                     # Show AST
  %(prog)s program.cp --verbose                 # Verbose output
        """
    )

    parser.add_argument("input", help="Input DSL file (.cp)")
    parser.add_argument("-o", "--output", help="Output C++ file (default: <input>.cpp)")
    parser.add_argument("--ast", action="store_true", help="Print AST visualization")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("--compile", action="store_true", help="Compile generated C++ (requires g++)")
    parser.add_argument("--run", action="store_true", help="Compile and run generated C++")

    args = parser.parse_args()

    # Read input file
    if not os.path.exists(args.input):
        print(f"❌ Error: Input file '{args.input}' not found")
        sys.exit(1)

    with open(args.input, 'r') as f:
        source = f.read()

    program_name = Path(args.input).stem

    # Create compiler
    compiler = CompilerPipeline(verbose=args.verbose)

    # Print AST if requested
    if args.ast:
        print("\n" + "="*70)
        print("AST Visualization")
        print("="*70)
        compiler.print_ast(source)
        print()

    # Compile
    print(f"\n{'='*70}")
    print(f"Compiling: {args.input}")
    print(f"{'='*70}\n")

    cpp_code, success = compiler.compile(source, program_name)

    if not success:
        print("\n❌ Compilation failed")
        sys.exit(1)

    # Write output
    output_file = args.output or f"{program_name}.cpp"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(cpp_code)

    print(f"\n✅ Successfully compiled!")
    print(f"📄 Output: {output_file}")
    print(f"📊 Size: {len(cpp_code)} bytes, {len(cpp_code.splitlines())} lines")

    # Optionally compile/run the C++
    if args.compile or args.run:
        print(f"\nCompiling C++ code...")
        exe_file = f"{program_name}_exec"
        compile_cmd = f"g++ -O2 {output_file} -o {exe_file}"
        ret = os.system(compile_cmd)
        if ret != 0:
            print(f"❌ C++ compilation failed")
            sys.exit(1)
        print(f"✅ C++ compiled: {exe_file}")

        if args.run:
            print(f"\nRunning {exe_file}...")
            os.system(f"./{exe_file}")


if __name__ == "__main__":
    main()
