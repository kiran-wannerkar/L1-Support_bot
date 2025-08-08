import pandas as pd
import os

# Create sample Spotfire issues data
data = {
    'Issue_ID': ['SF001', 'SF002', 'SF003', 'SF004', 'SF005'],
    'Issue_Type': ['Visualization', 'Data Connection', 'Performance', 'Chart Error', 'Filter Issue'],
    'Description': [
        'Unable to create bar chart with multiple categories',
        'Connection to SQL Server database failing',
        'Dashboard loading very slowly with large dataset',
        'Scatter plot not displaying correct data points',
        'Date filter not working properly in dashboard'
    ],
    'Solution': [
        'Use categorical axis and group by category field',
        'Check connection string and database permissions',
        'Optimize data queries and use data limiting',
        'Verify data types and null value handling',
        'Configure date format and range settings'
    ],
    'Status': ['Resolved', 'Resolved', 'Resolved', 'Resolved', 'Resolved']
}

# Create DataFrame
df = pd.DataFrame(data)

# Ensure data directory exists
os.makedirs('data', exist_ok=True)

# Save to Excel file
excel_path = r'data\spotfire_issues_200.xlsx'
full_path = os.path.abspath(excel_path)
df.to_excel(excel_path, index=False)

print(f"Created sample Excel file: {excel_path}")
print(f"Records created: {len(df)}")
print("Sample data includes visualization, connection, and performance issues")