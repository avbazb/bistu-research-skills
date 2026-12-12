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


def shifted_interval(base_interval, correction):
    lower, upper = base_interval
    return {'lower': str(lower - correction), 'upper': str(upper + correction)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rank', help='One-based rank, or auto for ceil((n+1) * minimum_coverage).')
    parser.add_argument('values', type=Decimal, nargs='+')
    parser.add_argument('--higher-level-rank', type=int,
                        help='Rank from the same formula at a higher stated quantile level.')
    parser.add_argument('--distinct-rank-coverage', action='store_true',
                        help='For an inclusive upper cutoff and distinct exchangeable scores.')
    parser.add_argument('--minimum-coverage', type=Fraction,
                        help='Compare both directions with a stated coverage bound such as 0.9.')
    parser.add_argument('--accept-when', choices=['at_most','at_least'], default='at_most',
                        help='Which side of the threshold accepts a score for the coverage check.')
    parser.add_argument('--test-score', type=Decimal, action='append', default=[],
                        help='Check whether this score passes both forms of the ascending cutoff.')
    parser.add_argument('--symmetric-interval', type=Decimal, metavar=('LOWER', 'UPPER'), nargs=2,
                        help='Apply each chosen threshold to lower minus q and upper plus q.')
    parser.add_argument('--render', type=Path, metavar=('DRAFT', 'OUTPUT'), nargs=2, action='append',
                        help='Fill calculation markers in a draft with this run\'s output.')
    args = parser.parse_args()
    if args.rank == 'auto':
        if args.minimum_coverage is None or args.higher_level_rank is not None:
            parser.error('auto requires --minimum-coverage and one quantile level')
        rank = ceil((len(args.values) + 1) * args.minimum_coverage)
    else:
        try:
            rank = int(args.rank)
        except ValueError:
            parser.error('rank must be an integer or auto')
    if args.test_score and args.accept_when != 'at_most':
        parser.error('--test-score checks the inclusive upper cutoff; omit it for a lower cutoff')
    if any(not value.is_finite() for value in (*args.values, *args.test_score)):
        parser.error('each sample value must be finite')
    if args.symmetric_interval is not None:
        if args.accept_when != 'at_most':
            parser.error('a value lies in [L-q, U+q] when max(L-y, y-U) <= q; '
                         'use --accept-when at_most with --symmetric-interval')
        lower, upper = args.symmetric_interval
        if not lower.is_finite() or not upper.is_finite() or lower > upper:
            parser.error('choose finite interval endpoints in increasing order')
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
    if args.distinct_rank_coverage or args.minimum_coverage is not None:
        for comparison in comparisons:
            coverage = distinct_score_coverage(comparison, args.accept_when == 'at_most') if distinct else None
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
                comparison['cutoff_operation'] = cutoff_operation(comparison, args.accept_when)
    if args.test_score:
        for comparison in comparisons:
            comparison['test_score_checks'] = compare_inclusion(args.values, args.test_score, comparison)
    if args.symmetric_interval is not None:
        for comparison in comparisons:
            if comparison['status'] != 'computed':
                continue
            comparison['intervals_by_direction'] = {
                direction: shifted_interval(args.symmetric_interval, Decimal(comparison[f'{direction}_value']))
                for direction in ('ascending', 'descending')
            }
            if operation := comparison.get('cutoff_operation'):
                comparison['selected_interval'] = comparison['intervals_by_direction'][operation['sort_direction']]
    if args.render:
        inputs = {draft.resolve() for draft, _ in args.render}
        outputs = {output.resolve() for _, output in args.render}
        if inputs & outputs or len(outputs) != len(args.render):
            parser.error('use a separate path for each rendered output')
        try:
            drafts = [(output, render(draft.read_text(encoding='utf-8-sig'), result)) for draft, output in args.render]
            for output, rendered in drafts:
                output.write_text(rendered, encoding='utf-8')
        except (OSError, ValueError) as error:
            parser.error(str(error))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
