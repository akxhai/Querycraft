import time
import pandas as pd

from llm.client import generate_sql
from llm.client import InvalidSQLResponseError
from sql.validator import validate_sql
from database.executor import execute_sql


def process_question(question):

    max_correction_attempts = 2
    invalid_sql = None
    failure_message = None

    for correction_attempts in range(max_correction_attempts + 1):
        try:
            if invalid_sql is None:
                generated_sql = generate_sql(question)
            else:
                generated_sql = generate_sql(
                    question,
                    invalid_sql=invalid_sql,
                    error_message=failure_message
                )
        except InvalidSQLResponseError as error:
            failure_message = str(error)
            invalid_sql = error.response
        else:
            valid, message = validate_sql(generated_sql)

            if valid:
                start_time = time.perf_counter()
                try:
                    result = execute_sql(generated_sql)
                except Exception as error:
                    failure_message = str(error)
                else:
                    execution_time = time.perf_counter() - start_time
                    df = pd.DataFrame(
                        result["rows"],
                        columns=result["columns"]
                    )

                    return {
                        "question": question,
                        "sql": generated_sql,
                        "dataframe": df,
                        "truncated": result["truncated"],
                        "execution_time": execution_time,
                        "validation_message": message,
                        "correction_attempts": correction_attempts
                    }
            else:
                failure_message = f"SQL validation failed: {message}"

            invalid_sql = generated_sql

        if correction_attempts >= max_correction_attempts:
            break

    raise ValueError(
        f"SQL could not be corrected after "
        f"{correction_attempts} attempt(s): {failure_message}"
    )
