
from .model import load_natlas_model
from .language_validator import validate_language

from .translator import (
    translate_to_english,
    translate_from_english
)

from .glossary import (
    GLOSSARY_PATH,
    load_glossary,
    build_glossary_search
)

from .legal_qa import generate_legal_answer

# MULTILINGUAL LEGAL PIPELINE

class MultilingualLegalPipeline:

    def __init__(self):

        print("Initialising multilingual legal pipeline...")

        # Loading N-ATLaS
        self.tokenizer, self.model = load_natlas_model()

        # Loading legal glossary
        glossary_entries = load_glossary(GLOSSARY_PATH)

        self.search_glossary = build_glossary_search(
            glossary_entries
        )

        print("Multilingual legal pipeline ready!")


    # PROCESSING THE USER'S QUESTION
    
    def process_question(
        self,
        question,
        language,
        legal_passages=None,
        speech_requested=False,
        tts_function=None
    ):

        language_name = str(language or "").strip().lower()

        # STEP 1: VALIDATION OF THE SELECTED LANGUAGE

        validation = validate_language(
            question,
            language_name
        )

        if validation["status"] != "valid":

            return {
                "status": "validation_failed",
                "message": validation["message"],
                "validation": validation
            }


        # STEP 2: TRANSLATING THE QUESTION INTO ENGLISH
        glossary_matches = None
        if language_name == "english":

            english_question = question

        else:

            english_question, glossary_matches = translate_to_english(
                text=question,
                source_language=language_name,
                tokenizer=self.tokenizer,
                model=self.model,
                search_glossary=self.search_glossary,
                return_glossary=True
            )

        # STEP 3: GENERATION OF THE LEGAL ANSWER

        english_result = generate_legal_answer(
            question=english_question,
            tokenizer=self.tokenizer,
            model=self.model,
            search_glossary=self.search_glossary,
            legal_passages=legal_passages,
            glossary_matches=glossary_matches
        )

        english_answer = english_result["answer"]


        # STEP 4: TRANSLATING THE ANSWER INTO THE SELECTED LANGUAGE

        if language_name == "english":

            final_answer = english_answer

        else:

            final_answer = translate_from_english(
                text=english_answer,
                target_language=language_name,
                tokenizer=self.tokenizer,
                model=self.model,
                search_glossary=self.search_glossary
            )


        # STEP 5: OPTIONAL TEXT-TO-SPEECH

        speech_result = {
            "status": "not_requested",
            "output": None
        }

        if speech_requested:

            if tts_function is None:

                speech_result = {
                    "status": "not_connected",
                    "output": None
                }

            else:

                try:

                    speech_output = tts_function(
                        text=final_answer,
                        language=language_name
                    )

                    speech_result = {
                        "status": "success",
                        "output": speech_output
                    }

                except Exception as error:

                    speech_result = {
                        "status": "failed",
                        "message": str(error),
                        "output": None
                    }


        # STEP 6: RETURNING THE RESULTS TO THE UI

        return {
            "status": "success",

            "original_question": question,
            "selected_language": language_name,

            "validation": validation,

            "english_question": english_question,

            "english_answer": english_answer,
            "final_answer": final_answer,

            "question_type": english_result[
                "question_type"
            ],

            "glossary_definitions": english_result[
                "glossary_definitions"
            ],

            "legal_passages": english_result[
                "legal_passages"
            ],

            "speech": speech_result
        }
