#!/usr/bin/env python3
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from decimal import Decimal

def test_unit_economics():
    """Test the unit_economics script with example input."""
    
    # Resolve script path relative to this test file
    script_dir = Path(__file__).parent
    script_path = script_dir / 'unit_economics.py'
    
    # Example input data
    example_input = {
        'idea_id': 'example-sdvosb-automation-addon',
        'idea_title': 'Example SDVOSB Automation Add-on',
        'price': 4000,
        'cogs_or_delivery_cost': 1200,
        'monthly_fixed_cost': 500,
        'cac': 800,
        'expected_units_per_month': 2,
        'average_retention_months': 6,
        'time_to_first_revenue_days': 45
    }
    
    # Create temporary files
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as inp:
        json.dump(example_input, inp)
        input_file = inp.name
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as out:
        output_file = out.name
    
    try:
        # Run the script
        result = subprocess.run(
            [sys.executable, str(script_path), '--input', input_file, '--out', output_file],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print(f"Script failed with return code {result.returncode}")
            print(f"stderr: {result.stderr}")
            return False
        
        # Read output
        with open(output_file, 'r') as f:
            output = json.load(f)
        
        # Convert numeric strings to Decimal for comparison
        ue = output['unit_economics']
        
        contribution_per_unit = Decimal(ue['contribution_per_unit'])
        contribution_margin_pct = Decimal(ue['contribution_margin_pct'])
        ltv = Decimal(ue['ltv'])
        ltv_cac = Decimal(ue['ltv_cac'])
        payback_months = Decimal(ue['payback_months'])
        break_even_units = Decimal(ue['break_even_units_per_month'])
        time_to_first_revenue_days = ue['time_to_first_revenue_days']
        
        # Assertions
        assertions = [
            (contribution_per_unit == Decimal('2800'), f"contribution_per_unit: expected 2800, got {contribution_per_unit}"),
            (contribution_margin_pct == Decimal('70.00'), f"contribution_margin_pct: expected 70.00, got {contribution_margin_pct}"),
            (ltv == Decimal('16800'), f"ltv: expected 16800, got {ltv}"),
            (ltv_cac == Decimal('21.0000'), f"ltv_cac: expected 21.0000, got {ltv_cac}"),
            (payback_months == Decimal('0.2857'), f"payback_months: expected 0.2857, got {payback_months}"),
            (break_even_units == Decimal('0.1786'), f"break_even_units_per_month: expected 0.1786, got {break_even_units}"),
            (time_to_first_revenue_days == 45, f"time_to_first_revenue_days: expected 45, got {time_to_first_revenue_days}"),
            (output['data_label'] == 'computed', f"data_label: expected 'computed', got {output['data_label']}")
        ]
        
        for assertion, message in assertions:
            if not assertion:
                print(f"FAIL: {message}")
                return False
        
        # Check that units changes don't affect contribution_margin_pct
        base_margin = Decimal(ue['contribution_margin_pct'])
        for sens_item in output['sensitivity']:
            if sens_item['assumption'] == 'expected_units_per_month':
                sens_margin = Decimal(sens_item['contribution_margin_pct']) if sens_item['contribution_margin_pct'] is not None else None
                if sens_margin != base_margin:
                    print(f"FAIL: expected_units_per_month sensitivity changed contribution_margin_pct from {base_margin} to {sens_margin}")
                    return False
        
        print("PASS")
        return True
    
    finally:
        # Clean up temp files
        Path(input_file).unlink(missing_ok=True)
        Path(output_file).unlink(missing_ok=True)

def test_missing_key():
    """Test that missing required key exits with code 2."""
    
    script_dir = Path(__file__).parent
    script_path = script_dir / 'unit_economics.py'
    
    # Input missing 'cac'
    example_input = {
        'idea_id': 'test',
        'idea_title': 'Test',
        'price': 1000,
        'cogs_or_delivery_cost': 300,
        'monthly_fixed_cost': 100,
        'expected_units_per_month': 1,
        'average_retention_months': 12
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as inp:
        json.dump(example_input, inp)
        input_file = inp.name
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as out:
        output_file = out.name
    
    try:
        result = subprocess.run(
            [sys.executable, str(script_path), '--input', input_file, '--out', output_file],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 2:
            print("PASS")
            return True
        else:
            print(f"FAIL: expected exit code 2, got {result.returncode}")
            return False
    
    finally:
        Path(input_file).unlink(missing_ok=True)
        Path(output_file).unlink(missing_ok=True)

if __name__ == '__main__':
    success = test_unit_economics() and test_missing_key()
    sys.exit(0 if success else 1)
