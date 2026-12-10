
from language_validator import validate_language

tests = [
    (
        "Everyone has the right to personal liberty.",
        "English"
    ),
    (
        "Gbogbo eniyan ni ẹtọ si ominira ara ẹni.",
        "Yoruba"
    ),
    (
        "Kowane mutum yana da hakkin samun 'yancin kai.",
        "Hausa"
    ),
    (
        "Onye ọ bụla nwere ikike na nnwere onwe nkeonwe.",
        "Igbo"
    ),
    (
        "Gbogbo eniyan ni ẹtọ si ominira ara ẹni.",
        "Hausa"
    )
]

for question, selected_language in tests:

    result = validate_language(
        question,
        selected_language
    )

    print("\nQuestion:", question)
    print("Selected:", selected_language)
    print("Result:", result)
