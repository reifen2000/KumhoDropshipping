import pandas as pd
import numpy as np

def calculate_safe_stock(stock_raw_list):
    df = pd.DataFrame({'stock_raw': stock_raw_list})
    
    # Logic from kumho_ftp.py
    # 1. Convert to numeric
    raw_stock = pd.to_numeric(
        df['stock_raw'].astype(str).str.replace(',', '.'), 
        errors='coerce'
    ).fillna(0).astype(int)

    # 2. Mask for Raw < 11
    mask_low_stock = raw_stock < 11
    
    # 3. Apply Buffer (Subtract 7)
    buffer_stock = raw_stock - 7
    
    # 4. Floor at 0
    safe_stock = buffer_stock
    safe_stock = safe_stock.clip(lower=0)
    
    # 5. Apply Threshold (Force 0 if raw < 11)
    safe_stock[mask_low_stock] = 0

    # 6. Sets of 4 - REMOVED
    # final_stock = (safe_stock // 4) * 4
    final_stock = safe_stock
    
    return final_stock.tolist()

# Test Cases
test_cases = [
    (6, 0),    # Raw < 11 -> 0
    (10, 0),   # Raw < 11 -> 0
    (11, 4),   # 11-7=4
    (12, 5),   # 12-7=5
    (15, 8),   # 15-7=8
    (16, 9),   # 16-7=9
    (19, 12),  # 19-7=12
    (49, 42),  # 49-7=42
    (100, 93), # 100-7=93
]

print("Running Safety Stock Logic Validation...")
failures = []
for raw, expected in test_cases:
    result = calculate_safe_stock([raw])[0]
    print(f"Raw: {raw} -> Expected: {expected}, Got: {result}")
    if result != expected:
        failures.append((raw, expected, result))

if failures:
    print("\nFAILED TESTS:")
    for raw, expected, result in failures:
        print(f"Raw: {raw} -> Expected: {expected}, Got: {result}")
    exit(1)
else:
    print("\nALL TESTS PASSED!")
    exit(0)
