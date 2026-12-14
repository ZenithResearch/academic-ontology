"""Compatibility entry point for scripts using the initial draft."""

import academic_ontology


def __getattr__(name):
    return getattr(academic_ontology, name)


if __name__ == "__main__":
    academic_ontology.main()
