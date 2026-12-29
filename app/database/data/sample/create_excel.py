
import pandas as pd

# Read the existing working CSV file.
df = pd.read_csv(
    "app/database/data/sample/employees.csv"
)

# Convert the DataFrame into a genuine Excel workbook.
df.to_excel(
    "app/database/data/sample/employees.xlsx",
    index=False,
    engine="openpyxl"
)

print("Excel file created successfully!")

# Display the Excel data.
print(pd.read_excel(
    "app/database/data/sample/employees.xlsx"
))

