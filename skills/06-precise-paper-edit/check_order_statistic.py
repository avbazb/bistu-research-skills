"""Compute one-based ranks in both directions without assuming a quantile rule."""

import argparse
from decimal import Decimal
from fractions import Fraction
import json
from math import ceil
from pathlib import Path

from render_calculations import render


def compare(values, rank):
    if rank < 1 or rank > len(values):
        return {
            'rank': rank, 'count': len(values), 'status': 'rank_outside_sample',
            'ascending_value': None, 'descending_value': None,
        }
    ordered = sorted(values)
    return {
        'rank': rank, 'count': len(ordered), 'status': 'computed',
        'ascending_value': str(ordered[rank - 1]),
        'descending_value': str(ordered[-rank]),
        'descending_rank_as_ascending_rank': len(ordered) + 1 - rank,
    }


def compare_levels(values, lower_level_rank, higher_level_rank):
    lower = compare(values, lower_level_rank)
    higher = compare(values, higher_level_rank)
    result = {'lower_level': lower, 'higher_level': higher}
    if lower['status'] == higher['status'] == 'computed':
        for direction in ('ascending', 'descending'):
            field = f'{direction}_value'
            result[f'{direction}_is_nondecreasing'] = Decimal(lower[field]) <= Decimal(higher[field])
    return result


def distinct_score_coverage(comparison, at_most=True):
    """Coverage of a one-sided cutoff for exchangeable, distinct scores."""
    if comparison['status'] != 'computed':
        return None
    total = comparison['count'] + 1
    ascending = comparison['rank']
    descending = comparison['descending_rank_as_ascending_rank']
    if not at_most:
        ascending, descending = total - ascending, total - descending
    return {'ascending_threshold':f'{ascending}/{total}', 'descending_threshold':f'{descending}/{total}'}


def compare_inclusion(values, test_scores, comparison):
    """Show an inclusive ascending cutoff and its strict lower-count rule."""
    if comparison['status'] != 'computed':
        return []
    cutoff = Decimal(comparison['ascending_value'])
    rank = comparison['rank']
    results = []
    for score in test_scores:
        lower_count = sum(value < score for value in values)
        results.append({
            'test_score': str(score),
            'strictly_smaller_calibration_count': lower_count,
            'passed_inclusive_cutoff': score <= cutoff,
            'passed_lower_count_rule': lower_count < rank,
        })
    return results


def cutoff_operation(comparison, accept_when):
    directions = comparison['coverage_compatible_directions']
    if len(directions) != 1:
        return None
    direction = directions[0]
    return {
        'sort_direction': direction,
        'rank_from_1': comparison['rank'],
        'threshold': comparison[f'{direction}_value'],
        'comparison': 'score <= threshold' if accept_when == 'at_most' else 'score >= threshold',
        'equivalent_opposite_rank_from_1': comparison['descending_rank_as_ascending_rank'],
    }


def check_printed_order(comparison, printed, accept_when, automatic_rank):
    """Build separate manuscript and evidence sentences from the rank check."""
    coverage = comparison['distinct_rank_coverage']
    bound = comparison['coverage_bound']
    directions = {'ascending': '从小到大', 'descending': '从大到小'}
    accepted = '不超过' if accept_when == 'at_most' else '不低于'
    decision = comparison['meets_coverage_bound'][f'{printed}_threshold']
    if automatic_rank:
        supported_order = 'ascending' if accept_when == 'at_most' else 'descending'
        manuscript = (
            f'将校准分数按{directions[supported_order]}排序。'
            '将校准分数个数加一，乘以目标覆盖率并向上取整，以该名次的分数作阈值。'
        )
    elif decision:
        manuscript = f'将校准分数按{directions[printed]}排序，用给定名次对应的分数作阈值。'
    else:
        manuscript = '用校准分数确定阈值。'
    return {
        'printed_direction': printed,
        'printed_meets_bound': decision,
        'manuscript_text_zh': manuscript + f'测试分数{accepted}阈值时通过检验。',
        'evidence_text_zh': (
            f"若 {comparison['count']} 个校准分数和一个测试分数可交换且无并列，"
            f"取第 {comparison['rank']} 名作阈值时，"
            f"从小到大排序的覆盖为 {coverage['ascending_threshold']}，"
            f"从大到小排序的覆盖为 {coverage['descending_threshold']}。"
            f"原文写作{directions[printed]}，该方向{'达到' if decision else '低于'}所述下界 {bound}。"
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rank', help='One-based rank, or auto for ceil((n+1) * minimum_coverage).')
    parser.add_argument('values', type=Decimal, nargs='+')
    parser.add_argument('--higher-level-rank', type=int,
                        help='Rank from the same formula at a higher stated quantile level.')
    parser.add_argument('--distinct-rank-coverage', action='store_true',
                        help='For an inclusive cutoff and distinct exchangeable scores.')
    parser.add_argument('--minimum-coverage', type=Fraction,
                        help='Compare both directions with a stated coverage bound such as 0.9.')
    source_rule = parser.add_mutually_exclusive_group()
    source_rule.add_argument('--accept-when', choices=['at_most','at_least'],
                             help='Which side of the threshold accepts a score (default: at_most).')
    source_rule.add_argument('--rule-example', nargs=3, type=Decimal, metavar=('THRESHOLD', 'ACCEPTED', 'REJECTED'),
                             help='Infer the direction from a checked accepted and rejected score on opposite sides.')
    parser.add_argument('--printed-order', choices=['ascending', 'descending'],
                        help='Check the direction as printed, with --minimum-coverage.')
    parser.add_argument('--test-score', type=Decimal, action='append', default=[],
                        help='Check whether this score passes both forms of the ascending cutoff.')
    parser.add_argument('--render', metavar=('DRAFT', 'OUTPUT'), action='append', type=Path, nargs=2,
                        help='Render a Markdown draft from these results before writing JSON to stdout.')
    args = parser.parse_args()
    accept_when = args.accept_when or 'at_most'
    rule_example = None
    if args.rule_example:
        threshold, accepted, rejected = args.rule_example
        if (not all(value.is_finite() for value in args.rule_example)
                or not min(accepted, rejected) < threshold < max(accepted, rejected)):
            parser.error('the accepted and rejected examples must be finite and on opposite sides of the threshold')
        accept_when = 'at_most' if accepted < threshold else 'at_least'
        rule_example = {'threshold': str(threshold), 'accepted': str(accepted), 'rejected': str(rejected),
                        'accept_when': accept_when}
    if args.rank == 'auto':
        if args.minimum_coverage is None or args.higher_level_rank is not None:
            parser.error('auto requires --minimum-coverage and one quantile level')
        rank = ceil((len(args.values) + 1) * args.minimum_coverage)
    else:
        try:
            rank = int(args.rank)
        except ValueError:
            parser.error('rank must be an integer or auto')
    if args.printed_order and args.minimum_coverage is None:
        parser.error('--printed-order requires --minimum-coverage')
    if args.test_score and accept_when != 'at_most':
        parser.error('--test-score checks the inclusive upper cutoff; omit it for a lower cutoff')
    if any(not value.is_finite() for value in (*args.values, *args.test_score)):
        parser.error('each sample value must be finite')
    distinct = len(set(args.values)) == len(args.values)
    if args.minimum_coverage is not None:
        if not 0 <= args.minimum_coverage <= 1:
            parser.error('minimum coverage must lie between zero and one')
        if not distinct:
            parser.error('choose distinct scores to test coverage by counting the possible ranks')
    if args.higher_level_rank is None:
        result = compare(args.values, rank)
        comparisons = (result,)
    else:
        result = compare_levels(args.values, rank, args.higher_level_rank)
        comparisons = (result['lower_level'], result['higher_level'])
    if rule_example is not None:
        result['rule_example'] = rule_example
    if args.distinct_rank_coverage or args.minimum_coverage is not None:
        for comparison in comparisons:
            coverage = distinct_score_coverage(comparison, accept_when == 'at_most') if distinct else None
            comparison['distinct_rank_coverage'] = coverage
            if coverage is not None and args.minimum_coverage is not None:
                comparison['coverage_bound'] = str(args.minimum_coverage)
                comparison['meets_coverage_bound'] = {
                    name: Fraction(value) >= args.minimum_coverage for name,value in coverage.items()
                }
                comparison['coverage_compatible_directions'] = [
                    direction for direction in ('ascending','descending')
                    if comparison['meets_coverage_bound'][f'{direction}_threshold']
                ]
                comparison['cutoff_operation'] = cutoff_operation(comparison, accept_when)
                if args.printed_order:
                    comparison['source_check'] = check_printed_order(
                        comparison, args.printed_order, accept_when, args.rank == 'auto'
                    )
    if args.test_score:
        for comparison in comparisons:
            comparison['test_score_checks'] = compare_inclusion(args.values, args.test_score, comparison)
    if args.render:
        inputs = {draft.resolve() for draft, _ in args.render}
        outputs = {output.resolve() for _, output in args.render}
        if inputs & outputs or len(outputs) != len(args.render):
            parser.error('use a separate path for each rendered output')
        rendered = [(output, render(draft.read_text(encoding='utf-8-sig'), result))
                    for draft, output in args.render]
        for output, manuscript in rendered:
            output.write_text(manuscript, encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
