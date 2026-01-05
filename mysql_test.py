import mysql.connector
from mysql.connector import Error

def insert_opportunity_data():
    try:
        print("Setting up MYSQL Connection")
        # Database connection parameters
        connection = mysql.connector.connect(
            host='db-senzcraft-dev.mysql.database.azure.com',
            database='db_projectx',
            user='scoutadmin',
            password='1@scout2345'
        )

        if connection.is_connected():
            cursor = connection.cursor()
            print("Connection Successful")

            # SQL INSERT statement
            insert_query = """
            INSERT INTO db_projectx.t_scout_opportunity_detail (opportunity_id, opportunity_source, opportunity_summary, identified_date, 
                entities, location_city, opportunity_type, size_capacity, business_unit, 
                opportunity_channel, opportunity_status, reject_reason, alert_id, 
                status_id, opportunity_org_id, location_state, location_country
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """

            # Data values
            data_values = (
                None, "www.IPL_T20.com", "KKR top of table", "2025-10-04 09:09:09", 
                "cricket, IPL", "Kolkata", "Extension", "7 Crores INR", "BCCI", 
                "News", "New", None, None, None, None, "Tamilnadu", "India"
            )

            # Execute the query
            cursor.execute(insert_query, data_values)
            connection.commit()
            print("Data inserted successfully into t_scout_opportunity_detail table")

    except Error as e:
        print(f"Error: {e}")

    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()
            print("MySQL connection closed")

if __name__ == "__main__":
    insert_opportunity_data()