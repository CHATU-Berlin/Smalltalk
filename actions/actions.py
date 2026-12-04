"""Rasa SDK adapter for Smalltalk replies."""

from typing import Any, Dict, List, Text

from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher

from ..action_logic import ask_llm, get_examples, grid_search, respond, translate

__all__ = ("ActionLLM", "ask_llm", "translate", "get_examples", "grid_search")


class ActionLLM(Action):
    def name(self) -> Text:
        return "action_llm"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        return respond(dispatcher, tracker, domain)
