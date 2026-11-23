"""
Financial Model Engine
Calculates complete financial statement metrics, cost models, operating statuses,
and plotting datasets for the Break-Even Analysis System.
"""

from typing import Dict, Any, List, Optional
import math
from .newton_raphson import solve_newton_raphson, format_inr


def evaluate_revenue(Q: float, p: float) -> float:
    """R(Q) = p * Q"""
    return p * Q


def evaluate_variable_cost(Q: float, a: float, b: float = 0.0) -> float:
    """VC(Q) = a * Q + b * Q^2"""
    return (a * Q) + (b * (Q ** 2))


def evaluate_total_cost(Q: float, F: float, a: float, b: float = 0.0) -> float:
    """TC(Q) = F + a * Q + b * Q^2"""
    return F + evaluate_variable_cost(Q, a, b)


def evaluate_profit(Q: float, F: float, p: float, a: float, b: float = 0.0) -> float:
    """pi(Q) = R(Q) - TC(Q) = (p - a)*Q - b*Q^2 - F"""
    return evaluate_revenue(Q, p) - evaluate_total_cost(Q, F, a, b)


def generate_chart_data(
    F: float,
    p: float,
    a: float,
    b: float,
    Q_be: float,
    Q_exp: float,
    Q_desired: Optional[float] = None
) -> Dict[str, Any]:
    """
    Generates high-resolution data points for Chart.js and Matplotlib.
    Ensures exact insertion of Break-Even and Expected points for precision.
    """
    targets = [Q_be, Q_exp]
    if Q_desired and Q_desired > 0:
        targets.append(Q_desired)
    
    max_target = max(targets) if targets else 100.0
    Q_max = max(max_target * 1.5, 50.0)
    
    # Generate 45 evenly distributed points
    step = Q_max / 45.0
    q_points = [round(i * step, 2) for i in range(46)]
    
    # Insert specific critical points if not already present
    for pt in [round(Q_be, 2), round(Q_exp, 2)]:
        if pt > 0 and pt not in q_points:
            q_points.append(pt)
    if Q_desired and Q_desired > 0:
        pt_d = round(Q_desired, 2)
        if pt_d not in q_points:
            q_points.append(pt_d)
            
    q_points = sorted(list(set(q_points)))
    
    labels = []
    revenue_data = []
    total_cost_data = []
    fixed_cost_data = []
    profit_data = []
    
    for q in q_points:
        labels.append(q)
        rev = evaluate_revenue(q, p)
        tc = evaluate_total_cost(q, F, a, b)
        revenue_data.append(round(rev, 2))
        total_cost_data.append(round(tc, 2))
        fixed_cost_data.append(round(F, 2))
        profit_data.append(round(rev - tc, 2))
        
    be_revenue = evaluate_revenue(Q_be, p)
    
    return {
        'labels': labels,
        'revenue': revenue_data,
        'total_cost': total_cost_data,
        'fixed_cost': fixed_cost_data,
        'profit': profit_data,
        'break_even_point': {
            'x': round(Q_be, 2),
            'y': round(be_revenue, 2),
            'formatted_x': f"{round(Q_be, 2):,.2f} Units",
            'formatted_y': format_inr(be_revenue)
        },
        'expected_point': {
            'x': round(Q_exp, 2),
            'y': round(evaluate_revenue(Q_exp, p), 2),
            'profit': round(evaluate_profit(Q_exp, F, p, a, b), 2),
            'formatted_x': f"{round(Q_exp, 2):,.2f} Units"
        }
    }


def analyze_business(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main business computation service.
    Executes Newton-Raphson for Break-Even and Desired Profit,
    computes operational figures, and provides diagnostic advice.
    """
    business_name = params.get('business_name', 'My Business').strip() or 'My Business'
    product_name = params.get('product_name', 'Product').strip() or 'Product'
    cost_model = params.get('cost_model', 'linear').lower()
    
    try:
        F = float(params.get('fixed_cost', 0.0))
        p = float(params.get('price', 0.0))
        a = float(params.get('var_cost_a', 0.0))
        b = float(params.get('var_cost_b', 0.0)) if cost_model == 'nonlinear' else 0.0
        Q_exp = float(params.get('expected_quantity', 0.0))
        Pd = float(params.get('desired_profit', 0.0))
    except (ValueError, TypeError) as e:
        return {
            'success': False,
            'error': f'Invalid input format. Please ensure all numerical inputs are valid numbers. Details: {str(e)}'
        }

    # 1. Newton-Raphson for Break-Even Quantity (target profit = 0)
    nr_be_result = solve_newton_raphson(
        F=F, p=p, a=a, b=b,
        target_profit=0.0,
        purpose="Break-Even Analysis"
    )
    if not nr_be_result['success']:
        return {
            'success': False,
            'error': nr_be_result['error']
        }
        
    Q_be = nr_be_result['root']

    # 2. Newton-Raphson for Desired Profit Quantity (target profit = Pd)
    nr_profit_result = None
    Q_desired = None
    if Pd > 0:
        nr_profit_result = solve_newton_raphson(
            F=F, p=p, a=a, b=b,
            target_profit=Pd,
            purpose="Desired Profit Target"
        )
        if nr_profit_result['success']:
            Q_desired = nr_profit_result['root']
        else:
            # Informational notice: break-even succeeded, but desired profit might be unreachable
            nr_profit_result = {
                'success': False,
                'purpose': 'Desired Profit Target',
                'error': nr_profit_result['error']
            }

    # 3. Calculate financial metrics at Expected Quantity Q_exp
    expected_revenue = evaluate_revenue(Q_exp, p)
    expected_var_cost = evaluate_variable_cost(Q_exp, a, b)
    expected_total_cost = evaluate_total_cost(Q_exp, F, a, b)
    expected_profit = evaluate_profit(Q_exp, F, p, a, b)

    # 4. Determine Business Status
    if expected_profit > 1.0:
        status_code = 'PROFIT'
        status_label = 'Operating at Profit'
        status_badge_class = 'badge-profit'
        status_description = (
            f"At expected sales of {Q_exp:,.2f} units, your business is comfortably above the break-even volume "
            f"({Q_be:,.2f} units) and is expected to generate a net profit of {format_inr(expected_profit)}."
        )
    elif expected_profit < -1.0:
        status_code = 'LOSS'
        status_label = 'Operating at Loss'
        status_badge_class = 'badge-loss'
        shortfall = Q_be - Q_exp
        status_description = (
            f"At expected sales of {Q_exp:,.2f} units, your business falls short of the break-even volume by "
            f"{shortfall:,.2f} units, resulting in an expected operating loss of {format_inr(abs(expected_profit))}."
        )
    else:
        status_code = 'BREAK_EVEN'
        status_label = 'Operating at Exact Break-Even Point'
        status_badge_class = 'badge-breakeven'
        status_description = (
            f"At expected sales of {Q_exp:,.2f} units, your revenue exactly covers all fixed and variable costs. "
            f"Net operating profit is {format_inr(0.0)}."
        )

    # 5. Additional small-business indicators
    unit_contribution_margin = p - a
    cm_ratio = ((p - a) / p * 100.0) if p > 0 else 0.0
    margin_of_safety_units = Q_exp - Q_be
    margin_of_safety_percent = (margin_of_safety_units / Q_exp * 100.0) if Q_exp > 0 else 0.0

    be_revenue = evaluate_revenue(Q_be, p)
    be_total_cost = evaluate_total_cost(Q_be, F, a, b)

    # 6. Chart datasets
    chart_data = generate_chart_data(
        F=F, p=p, a=a, b=b,
        Q_be=Q_be, Q_exp=Q_exp,
        Q_desired=Q_desired
    )

    return {
        'success': True,
        'business_name': business_name,
        'product_name': product_name,
        'cost_model': cost_model,
        'inputs': {
            'fixed_cost': F,
            'price': p,
            'var_cost_a': a,
            'var_cost_b': b,
            'expected_quantity': Q_exp,
            'desired_profit': Pd,
            'formatted': {
                'fixed_cost': format_inr(F),
                'price': format_inr(p),
                'var_cost_a': format_inr(a),
                'var_cost_b': f"{b:.6f}" if cost_model == 'nonlinear' else "0.0",
                'expected_quantity': f"{Q_exp:,.2f} Units",
                'desired_profit': format_inr(Pd)
            }
        },
        'results': {
            'break_even_quantity': Q_be,
            'break_even_revenue': be_revenue,
            'expected_revenue': expected_revenue,
            'expected_variable_cost': expected_var_cost,
            'expected_total_cost': expected_total_cost,
            'expected_profit_loss': expected_profit,
            'required_quantity_desired_profit': Q_desired,
            'unit_contribution_margin': unit_contribution_margin,
            'cm_ratio': round(cm_ratio, 2),
            'margin_of_safety_units': round(margin_of_safety_units, 2),
            'margin_of_safety_percent': round(margin_of_safety_percent, 2),
            'status': {
                'code': status_code,
                'label': status_label,
                'badge_class': status_badge_class,
                'description': status_description
            },
            'formatted': {
                'break_even_quantity': f"{Q_be:,.2f} Units",
                'break_even_revenue': format_inr(be_revenue),
                'expected_revenue': format_inr(expected_revenue),
                'expected_variable_cost': format_inr(expected_var_cost),
                'expected_total_cost': format_inr(expected_total_cost),
                'expected_profit_loss': format_inr(expected_profit),
                'required_quantity_desired_profit': f"{Q_desired:,.2f} Units" if Q_desired is not None else "Not Achievable",
                'unit_contribution_margin': format_inr(unit_contribution_margin),
                'cm_ratio': f"{cm_ratio:.2f}%",
                'margin_of_safety_units': f"{margin_of_safety_units:,.2f} Units",
                'margin_of_safety_percent': f"{margin_of_safety_percent:.2f}%"
            }
        },
        'newton_raphson_break_even': nr_be_result,
        'newton_raphson_desired_profit': nr_profit_result,
        'chart_data': chart_data
    }


def compute_what_if(baseline_params: Dict[str, Any], modified_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compares baseline financial results with modified What-If parameters.
    Returns side-by-side comparison with deltas and business insights.
    """
    baseline_analysis = analyze_business(baseline_params)
    if not baseline_analysis['success']:
        return {'success': False, 'error': f"Baseline error: {baseline_analysis['error']}"}

    # Merge modified parameters onto baseline
    whatif_inputs = dict(baseline_params)
    whatif_inputs.update(modified_params)
    
    whatif_analysis = analyze_business(whatif_inputs)
    if not whatif_analysis['success']:
        return {'success': False, 'error': whatif_analysis['error']}

    base_r = baseline_analysis['results']
    what_r = whatif_analysis['results']

    def calc_delta(new_val, old_val):
        if old_val is None or new_val is None:
            return {'diff': None, 'pct': None, 'direction': 'neutral'}
        diff = new_val - old_val
        pct = (diff / abs(old_val) * 100.0) if old_val != 0 else 0.0
        direction = 'positive' if diff > 0 else ('negative' if diff < 0 else 'neutral')
        return {
            'diff': round(diff, 2),
            'pct': round(pct, 2),
            'direction': direction,
            'formatted_diff': format_inr(diff) if isinstance(old_val, float) and abs(old_val) > 10 else f"{diff:,.2f}",
            'formatted_pct': f"{pct:+.1f}%"
        }

    comparison = {
        'break_even_quantity': {
            'baseline': base_r['break_even_quantity'],
            'whatif': what_r['break_even_quantity'],
            'delta': calc_delta(what_r['break_even_quantity'], base_r['break_even_quantity']),
            'formatted_baseline': base_r['formatted']['break_even_quantity'],
            'formatted_whatif': what_r['formatted']['break_even_quantity']
        },
        'expected_total_cost': {
            'baseline': base_r['expected_total_cost'],
            'whatif': what_r['expected_total_cost'],
            'delta': calc_delta(what_r['expected_total_cost'], base_r['expected_total_cost']),
            'formatted_baseline': base_r['formatted']['expected_total_cost'],
            'formatted_whatif': what_r['formatted']['expected_total_cost']
        },
        'expected_profit_loss': {
            'baseline': base_r['expected_profit_loss'],
            'whatif': what_r['expected_profit_loss'],
            'delta': calc_delta(what_r['expected_profit_loss'], base_r['expected_profit_loss']),
            'formatted_baseline': base_r['formatted']['expected_profit_loss'],
            'formatted_whatif': what_r['formatted']['expected_profit_loss']
        },
        'required_quantity_desired_profit': {
            'baseline': base_r['required_quantity_desired_profit'],
            'whatif': what_r['required_quantity_desired_profit'],
            'delta': calc_delta(what_r['required_quantity_desired_profit'], base_r['required_quantity_desired_profit']),
            'formatted_baseline': base_r['formatted']['required_quantity_desired_profit'],
            'formatted_whatif': what_r['formatted']['required_quantity_desired_profit']
        }
    }

    return {
        'success': True,
        'baseline': baseline_analysis,
        'whatif': whatif_analysis,
        'comparison': comparison
    }
