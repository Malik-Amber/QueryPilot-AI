
import pandas as pd

# Read CSV file
df = pd.read_csv("app/database/data/sample/employees.csv")

# Display complete data
print(df)

# Display first five rows
print(df.head())

# Display column names
print(df.columns)

# Display data types
print(df.dtypes)
print(df.isnull().sum().sum())