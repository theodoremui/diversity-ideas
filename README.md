# Retrieval-Augmented Drafting

Author: Theodore Mui (tedmui@stanford.edu)

This project studies what happens to a writer's local details when an AI assistant drafts with retrieved newspaper passages. It grew out of a broader study of ideas in student newspapers.

**Start with the [study and its result](studies/retrieval_augmented_drafting/README.md).** This exploratory experiment was previously called Study Q.

In the experiment, drafts with related passages kept fewer of the local names in reconstructed writer notes or headlines, even though the density of local names in the drafts increased. The study uses 300 columns and three small models. It does not establish what happens in real writing workflows.

The [study map](STUDY_MAP.md) connects the result to its methods, original records, earlier research and data tools.

## Article collection

The local [opinion collection CLI](src/ingest/opinions/README.md) and [coverage reports](docs/opinions/README.md) support the underlying newspaper archive. The [data guide](data/README.md) explains where the local article text, study inputs and drafts live.

For a read-only inventory, run:

```sh
uv run python -m src.ingest.opinions status
```

## Development

Install the dependencies and run the tests from the repository root:

```sh
uv sync --frozen --group dev --group collapse-wild
uv run --frozen --group collapse-wild python -m pytest tests
```

The earlier embedding study and the shared article collector remain available through the [study map](STUDY_MAP.md).
