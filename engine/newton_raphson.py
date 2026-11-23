"""
Newton-Raphson Numerical Method Engine
Calculates Break-Even Quantity and Desired Profit Quantity using iterative root finding.

Mathematical Model:
Revenue: R(Q) = p * Q
Variable Cost: VC(Q) = a * Q + b * Q^2
Fixed Cost: F
Profit: pi(Q) = R(Q) - TC(Q) = (p - a)*Q - b*Q^2 - F

Break-Even Condition:
f(Q) = (p - a)*Q - b*Q^2 - F = 0
Derivative:
f'(Q) = (p - a) - 2*b*Q

Desired Profit Condition (target profit Pd):
g(Q) = (p - a)*Q - b*Q^2 - (F + Pd) = 0
Derivative:
g'(Q) = (p - a) - 2*b*Q

Iteration formula:
Q(n+1) = Q(n) - f(Q(n)) / f'(Q(n))
"""

from typing import Dict, Any, List, Optional
import math

def format_inr(number: Optional[float], include_symbol: bool = True, decimals: int = 2) -> str:
    """Format a number into Indian Rupee numbering format (Lakhs / Crores)."""
    if number is None:
        return '₹ 0.00' if include_symbol else '0.00'
    is_negative = number < 0
    num_abs = abs(number)
    
    parts = f'{num_abs:.{decimals}f}'.split('.')
    integer_part = parts[0]
    decimal_part = '.' + parts[1] if decimals > 0 else ''
    
    if len(integer_part) > 3:
        last3 = integer_part[-3:]
        remaining = integer_part[:-3]
        groups = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)
        formatted_int = ','.join(groups) + ',' + last3
    else:
        formatted_int = integer_part
        
    res = f'{formatted_int}{decimal_part}'
    if is_negative:
        res = '-' + res
    if include_symbol:
        res = ('-₹ ' if is_negative else '₹ ') + res.replace('-', '')
    return res


def solve_newton_raphson(
    F: float,
    p: float,
    a: float,
    b: float = 0.0,
    target_profit: float = 0.0,
    tol: float = 1e-5,
    max_iter: int = 100,
    purpose: str = "Break-Even"
) -> Dict[str, Any]:
    """
    Executes Newton-Raphson iteration to solve for quantity Q:
    (p - a)*Q - b*(Q^2) - (F + target_profit) = 0
    
    Returns a dictionary with status, root, iteration count, iteration history, and diagnostics.
    """
    C = F + target_profit
    
    # 1. Validation checks
    if p <= 0:
        return {
            'success': False,
            'purpose': purpose,
            'error': 'Selling price per unit must be greater than zero.'
        }
    if F < 0:
        return {
            'success': False,
            'purpose': purpose,
            'error': 'Monthly fixed cost cannot be negative.'
        }
    if a < 0:
        return {
            'success': False,
            'purpose': purpose,
            'error': 'Variable cost per unit cannot be negative.'
        }
        
    # Check linear condition: if b == 0 and p <= a
    if abs(b) < 1e-12:
        if p <= a:
            return {
                'success': False,
                'purpose': purpose,
                'error': f'Selling price ({format_inr(p)}) must exceed variable cost ({format_inr(a)}) to generate a positive contribution margin. At this price, every unit sold increases the loss by {format_inr(a - p)}.'
            }
        if C < 0:
            return {
                'success': False,
                'purpose': purpose,
                'error': 'Target cost plus profit cannot be negative.'
            }
            
    # Check nonlinear condition
    if abs(b) > 1e-12:
        # Profit curve is pi(Q) = -b*Q^2 + (p - a)*Q - C
        # Discriminant of b*Q^2 - (p - a)*Q + C = 0
        disc = (p - a) ** 2 - 4 * b * C
        if disc < 0:
            if b > 0:
                max_q = (p - a) / (2 * b)
                max_profit = ((p - a) ** 2) / (4 * b) - F
                return {
                    'success': False,
                    'purpose': purpose,
                    'error': (
                        f'Under the nonlinear cost coefficient b = {b}, total production cost exceeds revenue at all output levels. '
                        f'The maximum possible operational profit is {format_inr(max_profit)} at {max_q:,.1f} units, '
                        f'which cannot meet the required target of {format_inr(C)}. '
                        f'Consider increasing selling price or reducing fixed/variable costs.'
                    )
                }
            else:
                return {
                    'success': False,
                    'purpose': purpose,
                    'error': 'No real solution exists for the specified cost and target profit parameters.'
                }

    # 2. Heuristic Initial Estimate Q0
    if abs(b) < 1e-12:
        # Linear case: start at a reasonable initial guess, e.g. 1.0 or half linear estimate
        lin_approx = C / (p - a) if (p - a) > 0 else 1.0
        Q0 = max(1.0, lin_approx * 0.5)
    else:
        # Quadratic case with b != 0
        if b > 0:
            # We want the lower positive root (entry break-even point)
            # Discriminant is >= 0
            # Vertex is (p - a)/(2b)
            # Start to the left of the root to ensure robust upward convergence
            lin_approx = C / (p - a) if (p - a) > 0 else 1.0
            Q0 = max(1.0, min(10.0, lin_approx * 0.2))
        else:
            # b < 0: Economies of scale
            lin_approx = C / (p - a) if (p - a) > 0 else 1.0
            Q0 = max(1.0, lin_approx)

    history: List[Dict[str, Any]] = []
    Q = float(Q0)
    converged = False

    for n in range(max_iter):
        f_val = (p - a) * Q - b * (Q ** 2) - C
        df_val = (p - a) - 2 * b * Q

        # Check for division by zero or extremum
        if abs(df_val) < 1e-10:
            # Slope is nearly flat (e.g., at vertex of quadratic). Nudge slightly to continue iteration.
            df_val = 1e-5 if df_val >= 0 else -1e-5

        # Newton-Raphson update step
        step_delta = f_val / df_val
        Q_next = Q - step_delta

        # Physical domain guard: Production quantity Q cannot be negative
        if Q_next <= 0:
            Q_next = max(0.1, Q / 2.0)

        step_error = abs(Q_next - Q)

        history.append({
            'iteration': n + 1,
            'Q_current': round(Q, 4),
            'f_Q': round(f_val, 4),
            'df_Q': round(df_val, 4),
            'Q_next': round(Q_next, 4),
            'step_delta': round(step_delta, 4),
            'error': round(step_error, 4)
        })

        # Convergence criteria: function value close to 0 and step size small
        if abs(f_val) < tol or step_error < tol:
            converged = True
            Q = Q_next
            break

        Q = Q_next

    if not converged:
        return {
            'success': False,
            'purpose': purpose,
            'error': f'Newton-Raphson method did not reach tolerance {tol} within {max_iter} iterations.'
        }

    # Final root validation: check that Q > 0 and f(Q) is genuinely near 0
    final_f = (p - a) * Q - b * (Q ** 2) - C
    if Q <= 0 or abs(final_f) > 1.0:
        return {
            'success': False,
            'purpose': purpose,
            'error': 'Computed mathematical root is outside viable business operations (non-positive or non-convergent).'
        }

    return {
        'success': True,
        'purpose': purpose,
        'root': round(Q, 2),
        'iterations': len(history),
        'initial_guess': round(Q0, 4),
        'tolerance': tol,
        'final_f_val': round(final_f, 6),
        'history': history
    }
