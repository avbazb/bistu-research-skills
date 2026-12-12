"""Compute named rational expressions and write a LaTeX include file."""

import argparse
import ast
from decimal import Decimal, localcontext
from fractions import Fraction
import json
import operator
from pathlib import Path
import re
import shutil


OPERATIONS = {ast.Add: operator.add, ast.Sub: operator.sub,
              ast.Mult: operator.mul, ast.Div: operator.truediv}
FUNCTIONS = {'min': min, 'max': max, 'abs': abs}


def evaluate(expression, values):
    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return Fraction(ast.get_source_segment(expression, node))
        if isinstance(node, ast.Name) and node.id in values:
            return values[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATIONS:
            return OPERATIONS[type(node.op)](visit(node.left), visit(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            function = FUNCTIONS.get(node.func.id)
            if function is not None and node.args and not node.keywords:
                arguments = [visit(argument) for argument in node.args]
                return abs(*arguments) if function is abs else function(arguments)
        raise ValueError(f'Unsupported expression: {expression}')

    return visit(ast.parse(expression, mode='eval').body)


def render(expressions, decimals):
    values = {}
    lines = [
        '% Generated from the calculation input.',
        r'\newcommand{\TexCalculationRead}[2]{%',
        r'  \ifcsname TexCalculation#1:#2\endcsname',
        r'    \csname TexCalculation#1:#2\endcsname',
        r'  \else\PackageError{tex-calculation}{Unknown value #2}{Regenerate the calculation file.}\fi}',
        r'\newcommand{\TexCalculationExact}[1]{\TexCalculationRead{Exact}{#1}}',
        r'\newcommand{\TexCalculationDecimal}[1]{\TexCalculationRead{Decimal}{#1}}',
    ]
    for name, expression in expressions.items():
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9]*', name) or not isinstance(expression, str):
            raise ValueError(f'Expected a name and a quoted expression: {name!r}')
        value = evaluate(expression, values)
        values[name] = value
        exact = str(abs(value.numerator))
        if value.denominator != 1:
            exact = rf'\frac{{{exact}}}{{{value.denominator}}}'
        if value < 0:
            exact = '-' + exact
        with localcontext() as context:
            context.prec = max(28, len(str(abs(value.numerator))) + decimals + 4)
            decimal = format(Decimal(value.numerator) / Decimal(value.denominator), f'.{decimals}f')
        for form, display in (('Exact', exact), ('Decimal', decimal)):
            lines.append(rf'\expandafter\def\csname TexCalculation{form}:{name}\endcsname'
                         rf'{{\ensuremath{{{display}}}}}')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--decimals', type=int, default=5)
    parser.add_argument('--bundle', action='store_true', help='Include the generator in the output project')
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error('choose an output path different from the input file')
    if args.decimals < 0:
        parser.error('decimal places must be nonnegative')
    generator = Path(__file__).resolve()
    local = args.output.parent / generator.name
    if args.bundle and local.resolve() in {args.input.resolve(), args.output.resolve()}:
        parser.error('choose input and output paths different from the bundled generator')
    expressions = json.loads(args.input.read_bytes())
    args.output.write_text(render(expressions, args.decimals), encoding='utf-8')
    if args.bundle and local.resolve() != generator:
        shutil.copyfile(generator, local)
    print(args.output)


if __name__ == '__main__':
    main()
