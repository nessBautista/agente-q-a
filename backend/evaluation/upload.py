"""Create the dataset in LangSmith from the local JSON file. Run it once.

Usage: python -m evaluation.upload
"""

from langsmith import Client

from evaluation.dataset import DATASET_NAME, examples


def main() -> None:
    client = Client()
    if client.has_dataset(dataset_name=DATASET_NAME):
        print(f"'{DATASET_NAME}' already exists. Nothing to do.")
        return
    dataset = client.create_dataset(
        DATASET_NAME, description="Las 20 preguntas de prueba del caso práctico."
    )
    client.create_examples(dataset_id=dataset.id, examples=examples())
    print(f"Created '{DATASET_NAME}' with {len(examples())} examples.")


if __name__ == "__main__":
    main()
