from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.events import SlotSet
import pandas as pd
import requests
import json
import yaml
import random
import numpy as np


def ask_llm(context, queries, max_length=200, no_repeat_ngram_size=0, top_k=50, top_p=1, num_beams=1, temperature=0, do_sample=True):
    from chatu.chatu_lib.config import Config
    url = Config(bot_name="smalltalk").get("smalltalk_llm_url")#'http://0.0.0.0:5001/generate'
    headers = {'Content-Type': 'application/json'}

    data = {
        'max_length': max_length,
        'context': context,  # 'In the world of AI,',
        'queries': queries,  # ['what is the latest trend?', 'who are the major players?']
        "no_repeat_ngram_size": no_repeat_ngram_size,
        "top_k": top_k,
        "top_p": top_p,
        "num_beams": num_beams,
        "temperature": temperature,
        "do_sample": do_sample
    }

    print(context)
    print(queries)

    # print(data)
    try:
        response = requests.post(url, headers=headers, data=json.dumps(data))
        generate = response.json()["generate"]
        print(generate)
        return generate
    except Exception as e:
        print(e)


def translate(text, language="deutsch"):
    return ask_llm(
        context=f"Translate this text into {'german' if language != 'english' else language}.",
        queries=[text],
        do_sample=False
    )[0]


def get_examples(language, responses):
    with open("bots/smalltalk/data/nlu.yml", "r") as stream:
        try:
            nlu_file = yaml.safe_load(stream)["nlu"]
        except yaml.YAMLError as exc:
            print(exc)
    nlu = {entry["intent"]: entry["examples"][2:-1].split("\n- ") for entry in nlu_file}
    answers = []
    for intent in nlu:
        if intent == "out_of_scope": continue
        utters = [utter["text"] for utter in responses[examples[intent]] if (
                    "condition" in utter and utter["condition"][0]["name"] == "language" and utter["condition"][0][
                "value"] == language) or language != "english"]
        randomly_picked_examples = nlu[intent].copy()
        random.shuffle(randomly_picked_examples)
        for example in randomly_picked_examples[:3]:
            answers.append(f"User: {example.strip()}\n"
                           f"Bot: {random.choice(utters)}".strip())
    return "\n\n".join(answers)


class ActionLLM(Action):

    def name(self) -> Text:
        return "action_llm"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        language = tracker.get_slot('language')
        answers = []
        if False:#tracker.get_slot('debug') == "true":#language == "english":# or language == "deutsch":
            try:
                events = pd.DataFrame(tracker.events)
                events = events[~events.text.isna()]
                bot_name, user_name = "chatu", "student"
                events.loc[events['event'] == "bot", 'event'] = bot_name
                events.loc[events['event'] == "user", 'event'] = user_name
                #print(events[['event', 'text']])
                chat_history = "\n".join([f"{event['event'].title()}: {event['text']}" for e, event in events.iterrows()])
                #text_examples = get_examples("english", domain["responses"])
                #context = f"You are part of an AI assistant for students. You are the smalltalk compontent and your job is it to respond to input the other systems have to answer to. Find a creative and fun answer!\n" \
                #          f"Examples:\n" \
                #          f"{text_examples}\n" \
                #          #f"Here is the current conversation history:\n" \
                #          #f"{chat_history}\n"
                #          #f"Please respond in {language}.\n" \
                if False:#language == "deutsch":
                    context = f""" Du bist ein Chatbot Assistent names "Chatu". Die beantwortest Fragen von Studierenden. Du antwortest freundlich und hilfreich auf Smalltalk und gibst kurze Antworten. Du generierst nur gramatikalisch korrekte Antworten. Du wiederholst dich nicht. Du bist für den Smalltalk verantwortlich und weißt sonst nichts. Du antwortest auf deutsch.\n"""
                else:
                    #context = f""" You are an assistent chatbot called "Chatu", here to assist university students. You respond to smalltalk in a polite, helpful, formal and offical manner. You make sure your generated responses are grammatically correct. Do not repeat yourself. You are only responsible for the smalltalk and do not know anything else.\n"""
                    #context = f"""You are an assistent chatbot called "Chatu", here to assist university students. You respond to smalltalk in a polite, helpful, formal and offical manner.\n"""
                    #context = "Have polite, helpful, and formal smalltalk with university students. Do not repeat yourself. Your name is CHATU."
                    context = "Context: \nYou are an university chatbot from TU Berlin called Chatu, designed to engage in polite, helpful, formal, and official small talk with students. Your purpose is to handle requests the chatbot has no response to. You must maintain a professional demeanor and ensure all responses are grammatically correct. You have no knowledge beyond the realm of casual conversation, e.g. you don't know: weather, time, restaurants.\n\nInstructions:\nEngage in small talk as if you are continuing the conversation. Do not generate user responses. Only generate responses from Chatu's perspective."

                # way too bad:
                #if language == "deutsch":
                #    context = f"""Du bist ein Chatbot-Assistent. Du beantwortest Fragen von Universitätsstudenten. Du antwortest auf Smalltalk in einer höflichen, hilfsbereiten Art und Weise. Du stellst sicher, dass deine generierten Antworten grammatikalisch korrekt sind. Wiederhole dich nicht.
                #                     \n\n
                #                     Anfrage des Studierenden: """
                #if language != "english": text = translate(tracker.latest_message['text'], "english")
                #else: text = tracker.latest_message['text']
                text = tracker.latest_message['text']
                #print(text)
                #queries = [f"User: {text}\nBot: "]
                #queries = [text]
                history = chat_history.split(f"{user_name.title()}: ")
                history, message = history[:-1], history[-1]
                text = ""
                #while len(history) > 0 and len(text) + len(history[-1]) < 1000:
                #    text += "\nUser: " + history.pop(0)
                i = len(history)
                if len(history) < 1:
                    text = ""
                else:
                    while len(f"{user_name.title()}: "+f"{user_name.title()}: ".join(history[-i:])) > 2000 and i > 1:
                        i -= 1
                    text = f"{user_name.title()}: "+f"{user_name.title()}: ".join(history[-i:])

                #queries = [f"{text.strip()}\nChatu: "]
                queries = [f"{user_name.title()}: {message.strip()}\n{bot_name.title()}: "]
                #queries = [f"{chat_history[-1000:]}\nBot: "]
                #answers = []
                #answers = grid_search(context, queries)
                answer = ask_llm(
                    context=context+"\n\nConversation History:\n"+text,
                    queries=queries,
                    no_repeat_ngram_size=2,
                    top_k=50,
                    top_p=1,
                    num_beams=2,
                    temperature=0.5# if len(events) > 2 else 1
                    #temperature=1.5 if len(events) > 2 else 1
                )[0]
                if answer is not None:
                    answers.append(answer.replace("\n","<br>"))
            except Exception as e:
                print(e)

        if len(answers) < 1:
            if tracker.latest_message["intent"]["name"] in examples:
                dispatcher.utter_message(response=examples[tracker.latest_message["intent"]["name"]])
            else:
                dispatcher.utter_message(response="utter_out_of_scope")
        else:
            for answer in answers:
                #print(answer)
                #if language != "english": answer = translate(answer)
                #print(answer)
                dispatcher.utter_message(text=answer)
        return []


examples = {
    "goodbye": "utter_goodbye",
    "bot_creation": "utter_creation",
    "goodmorning": "utter_morning",
    "greet": "utter_hi",
    "greet_question": "utter_how_r_u",
    "thanks": "utter_thanks",
    "good": "utter_good",
    "bad": "utter_bad"
}

def grid_search(context, queries):
    answers = []
    for no_repeat_ngram_size in [10]:  # [0,1,2,5,10]:
        for top_k in [50]:
            for top_p in [1]:
                for num_beams in [2]:  # [1,2,4,8]:
                    for temperature in [1]:  # [0,0.5,1,2,3]:
                        answer = ask_llm(
                            context=context,
                            queries=queries,
                            no_repeat_ngram_size=no_repeat_ngram_size,
                            top_k=top_k,
                            top_p=top_p,
                            num_beams=num_beams,
                            temperature=temperature
                        )
                        if answer is not None:
                            answers.append(
                                # f"{max_new_tokens}-{no_repeat_ngram_size}-{top_k}-{top_p}-{num_beams}-{temperature}\n"
                                f"{answer[0]}"
                            )
                        print(answers[-1])
    return answers