#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

def quantize_decimal(value, places):
    """Quantize a Decimal to a given number of places."""
    if value is None:
        return None
    quantizer = Decimal(10) ** -places
    return value.quantize(quantizer, rounding=ROUND_HALF_UP)

def decimal_to_string(obj):
    """Recursively convert Decimal objects to strings for JSON serialization."""
    if isinstance(obj, Decimal):
        return str(obj)
    elif isinstance(obj, dict):
        return {k: decimal_to_string(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [decimal_to_string(item) for item in obj]
    else:
        return obj

def compute_unit_economics(data):
    """Compute unit economics metrics from input data."""
    assumptions = []
    
    # Extract required fields
    required_keys = [
        'idea_id', 'idea_title', 'price', 'cogs_or_delivery_cost',
        'monthly_fixed_cost', 'cac', 'expected_units_per_month'
    ]
    
    for key in required_keys:
        if key not in data:
            print(f"Error: missing required key '{key}'", file=sys.stderr)
            sys.exit(2)
    
    # Convert to Decimal
    try:
        price = Decimal(str(data['price']))
        cogs = Decimal(str(data['cogs_or_delivery_cost']))
        monthly_fixed_cost = Decimal(str(data['monthly_fixed_cost']))
        cac = Decimal(str(data['cac']))
        expected_units_per_month = Decimal(str(data['expected_units_per_month']))
    except (ValueError, TypeError) as e:
        print(f"Error: non-numeric money field: {e}", file=sys.stderr)
        sys.exit(2)
    
    # Compute LTV
    if 'ltv' in data:
        try:
            ltv = Decimal(str(data['ltv']))
        except (ValueError, TypeError) as e:
            print(f"Error: non-numeric ltv field: {e}", file=sys.stderr)
            sys.exit(2)
    else:
        if 'average_retention_months' not in data:
            print("Error: ltv missing and average_retention_months missing", file=sys.stderr)
            sys.exit(2)
        try:
            average_retention_months = Decimal(str(data['average_retention_months']))
        except (ValueError, TypeError) as e:
            print(f"Error: non-numeric average_retention_months: {e}", file=sys.stderr)
            sys.exit(2)
        contribution_per_unit = price - cogs
        ltv = contribution_per_unit * average_retention_months
        assumptions.append(f"ltv computed as contribution_per_unit * average_retention_months = {contribution_per_unit} * {average_retention_months}")
    
    # Compute contribution per unit
    contribution_per_unit = price - cogs
    
    # Compute contribution margin %
    if price > 0:
        contribution_margin_pct = quantize_decimal((contribution_per_unit / price) * Decimal(100), 2)
    else:
        contribution_margin_pct = None
    
    # Compute LTV/CAC
    if cac > 0:
        ltv_cac = quantize_decimal(ltv / cac, 4)
    else:
        ltv_cac = None
    
    # Compute payback months
    if contribution_per_unit > 0:
        payback_months = quantize_decimal(cac / contribution_per_unit, 4)
    else:
        payback_months = None
    
    # Compute break-even units per month
    if contribution_per_unit > 0:
        break_even_units_per_month = quantize_decimal(monthly_fixed_cost / contribution_per_unit, 4)
    else:
        break_even_units_per_month = None
    
    # Handle time_to_first_revenue_days
    if 'time_to_first_revenue_days' in data:
        time_to_first_revenue_days = data['time_to_first_revenue_days']
    else:
        if expected_units_per_month > 0:
            time_to_first_revenue_days = 30
            assumptions.append("time_to_first_revenue_days defaulted to 30 because expected_units_per_month > 0")
        else:
            time_to_first_revenue_days = None
    
    # Base unit economics
    unit_economics = {
        'contribution_per_unit': contribution_per_unit,
        'contribution_margin_pct': contribution_margin_pct,
        'ltv': ltv,
        'ltv_cac': ltv_cac,
        'payback_months': payback_months,
        'break_even_units_per_month': break_even_units_per_month,
        'time_to_first_revenue_days': time_to_first_revenue_days
    }
    
    # Compute sensitivity
    sensitivity = []
    multipliers = [Decimal('0.8'), Decimal('1.0'), Decimal('1.2')]
    
    for var in ['price', 'cogs_or_delivery_cost', 'cac', 'expected_units_per_month']:
        for mult in multipliers:
            varied_price = price if var != 'price' else price * mult
            varied_cogs = cogs if var != 'cogs_or_delivery_cost' else cogs * mult
            varied_cac = cac if var != 'cac' else cac * mult
            varied_expected_units = expected_units_per_month if var != 'expected_units_per_month' else expected_units_per_month * mult
            
            varied_contribution = varied_price - varied_cogs
            
            if varied_price > 0:
                varied_margin = quantize_decimal((varied_contribution / varied_price) * Decimal(100), 2)
            else:
                varied_margin = None
            
            if varied_contribution > 0:
                varied_payback = quantize_decimal(varied_cac / varied_contribution, 4)
            else:
                varied_payback = None
            
            # time_to_first_revenue_days passes through unless you have a rule
            varied_time_to_first_revenue = time_to_first_revenue_days
            
            sensitivity_item = {
                'assumption': var,
                'multiplier': mult,
                'price': varied_price,
                'cogs_or_delivery_cost': varied_cogs,
                'cac': varied_cac,
                'expected_units_per_month': varied_expected_units,
                'contribution_per_unit': varied_contribution,
                'contribution_margin_pct': varied_margin,
                'payback_months': varied_payback,
                'time_to_first_revenue_days': varied_time_to_first_revenue
            }
            sensitivity.append(sensitivity_item)
    
    output = {
        'data_label': 'computed',
        'idea_id': data['idea_id'],
        'idea_title': data['idea_title'],
        'unit_economics': unit_economics,
        'assumptions': assumptions,
        'sensitivity': sensitivity
    }
    
    return output

def main():
    parser = argparse.ArgumentParser(description='Unit economics calculator')
    parser.add_argument('--input', required=True, help='Input JSON file path')
    parser.add_argument('--out', required=True, help='Output JSON file path')
    
    args = parser.parse_args()
    
    try:
        with open(args.input, 'r') as f:
            input_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error reading input file: {e}", file=sys.stderr)
        sys.exit(2)
    
    result = compute_unit_economics(input_data)
    
    # Convert Decimals to strings for JSON serialization
    result_serializable = decimal_to_string(result)
    
    try:
        with open(args.out, 'w') as f:
            json.dump(result_serializable, f, indent=2)
    except (IOError, json.JSONEncodeError) as e:
        print(f"Error writing output file: {e}", file=sys.stderr)
        sys.exit(2)
    
    sys.exit(0)

if __name__ == '__main__':
    main()
