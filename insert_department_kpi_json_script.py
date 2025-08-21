import json
import psycopg2

# Database connection
try:
    conn = psycopg2.connect(
        host="localhost",
        user="murtuzapostgres",
        password="murtuza",
        dbname="mydb_2",
        port=5432
    )
    cursor = conn.cursor()
except psycopg2.OperationalError as e:
    print(f"Error connecting to PostgreSQL database: {e}")
    exit(1)

# Read JSON file
json_file = "./kpi_data/kpi_json/product_level_2.json"
with open(json_file, "r") as file:
    kpi_list = json.load(file)

if kpi_list:
    print("JSON keys:", list(kpi_list[0].keys()))

for row in kpi_list:
    # Extract data from the new JSON structure
    kpi_name = row.get('KpiName', 'N/A')
    department = row.get('department', 'N/A')
    level2 = row.get('level2', 'N/A')
    kpi_weightage = row.get('kpi_weightage', 0)
    measure = row.get('measure', 'N/A')
    data_source = row.get('data_source', 'N/A')
    index_name = row.get('index_name', 'N/A')
    frequency = row.get('frequency', 'N/A')
    is_automated = row.get('is_automated', False)
    default_score = row.get('default_score', 'N/A')
    formula_calculation = row.get('formula_calculation', 'N/A')
    score_rules = row.get('ScoreRules', [])

    # Use formula_calculation as description if available
    description = formula_calculation if formula_calculation != 'N/A' else kpi_name

    # Insert into KPI_LOOKUP
    cursor.execute("INSERT INTO KPI_LOOKUP (DESCRIPTION, KPI_NAME) VALUES (%s, %s) RETURNING ID", (description, kpi_name))
    kpi_id = cursor.fetchone()[0]

    # Get or create Frequency
    cursor.execute("SELECT ID FROM KPI_FREQUENCY WHERE frequency_name = %s", (frequency,))
    result = cursor.fetchone()
    if result:
        frequency_id = result[0]
    else:
        cursor.execute("INSERT INTO KPI_FREQUENCY (frequency_name) VALUES (%s) RETURNING ID", (frequency,))
        frequency_result = cursor.fetchone()
        if frequency_result:
            frequency_id = frequency_result[0]
        else:
            print(f"Error: Failed to insert or retrieve frequency ID for frequency '{frequency}'.")
            continue

    # Assume data_source_id is not used or set to None (adjust if needed)
    data_source_id=0
        # Get or create DATA_SOURCE
    cursor.execute("SELECT ID FROM DATA_SOURCE WHERE DESCRIPTION= %s", (data_source,))
    result = cursor.fetchone()
    if result:
         data_source_id = result[0]
    else:
        cursor.execute("INSERT INTO DATA_SOURCE (DEPT_ID, DESCRIPTION) VALUES (%s, %s) RETURNING ID", 
                 (dept_id, data_source))
        data_source_id = cursor.fetchone()[0]

    # Insert into kpi_details
    cursor.execute("""
        INSERT INTO kpi_details (kpi_id, kpi_weightage, data_source, measure, kpi_depend, index_name, frequency, is_automated, default_score)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (kpi_id, kpi_weightage, data_source_id, measure, None, index_name, frequency_id, is_automated, default_score))
    kpi_detail_id = cursor.fetchone()[0]

    # Insert department and level2 as applicability attributes
    if department != 'N/A' and department != '':
        cursor.execute("""
            INSERT INTO kpi_applicability (kpi_id, attribute_name, attribute_value)
            VALUES (%s, %s, %s)
        """, (kpi_detail_id, 'Department', department))
    
    if level2 != 'N/A' and level2 != '':
        cursor.execute("""
            INSERT INTO kpi_applicability (kpi_id, attribute_name, attribute_value)
            VALUES (%s, %s, %s)
        """, (kpi_detail_id, 'Level2', str(level2)))

    # Process ScoreRules
    for score_rule in score_rules:
        score = score_rule.get('Score', 0)
        conditions = score_rule.get('Conditions', [])
        
        # Insert into KPI_SCORE_RULE
        cursor.execute("INSERT INTO KPI_SCORE_RULE (KPI_ID, SCORE) VALUES (%s, %s) RETURNING RULE_ID", (kpi_detail_id, score))
        rule_id = cursor.fetchone()[0]
        
        # Process conditions for this rule
        for condition in conditions:
            condition_operator = condition.get('condition', 'N/A')
            condition_value = condition.get('value', 'N/A')
            field_name = condition.get('FieldName', 'N/A')
            field_lookup = condition.get('FieldLookup', 'N/A')
            
            # Get or create Field Lookup ID
            cursor.execute("SELECT FIELD_ID FROM field_lookup WHERE FIELD_DESCRIPTION = %s", (field_lookup,))
            result = cursor.fetchone()
            if result:
                field_id = result[0]
            else:
                cursor.execute("INSERT INTO field_lookup (FIELD_DESCRIPTION) VALUES (%s) RETURNING FIELD_ID", (field_lookup,))
                field_id = cursor.fetchone()[0]
            
            # Insert into KPI_RULE_CONDITIONS
            cursor.execute("INSERT INTO KPI_RULE_CONDITIONS (RULE_ID, FIELD_ID, CONDITION, VALUE) VALUES (%s, %s, %s, %s)",
                (rule_id, field_id, condition_operator, condition_value))

# Uncomment the following lines to commit and close the connection
conn.commit()
cursor.close()
conn.close()

print("Script execution completed. Please review and uncomment the commit lines if everything looks correct.")
