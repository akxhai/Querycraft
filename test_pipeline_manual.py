
from pipeline import process_question


if __name__ == "__main__":
    question = "Find the top 5 customers by spending"

    result = process_question(question)

    print("\nGenerated SQL:")
    print(result["sql"])

    print("\nQuery Results:")
    print(result["dataframe"].to_string(index=False))

    print("\nValidation:")
    print(result["validation_message"])
