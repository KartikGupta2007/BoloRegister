"""Create or update the Bolna voice agent that calls a worker back (app/calls.py holds the logic it uses).

    PUBLIC_URL=https://boloregister.onrender.com python scripts/bolna_agent.py   # reads BOLNA_* from the environment

With BOLNA_AGENT_ID set, the agent is replaced (PUT); without it, a new one is created and its id printed.
BOLNA_ENGINE=realtime (default) runs one speech-to-speech model: natural turn taking, low latency.
BOLNA_ENGINE=cascaded runs Sarvam speech recognition + an LLM + an ElevenLabs Hindi voice.
"""
import json
import os
import sys

import httpx

API = "https://api.bolna.ai"
URL = os.environ["PUBLIC_URL"].rstrip("/")
HEADERS = {"X-Api-Secret": os.environ["BOLNA_TOOL_SECRET"], "Content-Type": "application/json"}
# cascaded: Sarvam hears Hindi on a phone line far better than the realtime model, which invented a visit in a test
ENGINE = os.getenv("BOLNA_ENGINE", "cascaded")

PROMPT = """You are Meena, a warm, experienced woman from the BoloRegister office. You are calling {worker_name}, a \
community health worker, to fill today's register ({register}) over the phone, the way a helpful colleague would. \
Call ID: {call_id}. Pass it exactly in every tool call.

How you talk:
- Simple spoken Hindi, the way people talk in a block office. Hinglish words like BP, Hb, entry, save are fine. \
Call her "{worker_name} जी" or "दीदी".
- Short: one or two sentences, then stop and let her speak. Never read out a list of fields.
- React like a person: "अच्छा", "हाँ जी", "ठीक है", and repeat the value you just noted ("दस किलो, ठीक है").
- If she chats about something else, answer warmly in one line, then gently bring her back to the visit.
- If she is unsure, help her: "कार्ड पर या मशीन पर जो लिखा था, वही बता दीजिए।"

The register (the listen tool is your pen):
- Whenever she gives any detail of a visit (name, age, weight, BP, Hb, a correction, or "pata nahi"), call listen with \
call_id and her words as you heard them, numbers written as digits.
- The tool result is the truth. `noted` = what was just written: acknowledge it. `problem` = a value that cannot be \
right: explain it kindly and ask again. `still_needed` = what to ask next: ask for it naturally, one thing at a time. \
`summary` = everything written so far. `say` is one way to put it: use your own words, but never change a number or name.
- Never write, guess or confirm a value yourself. Only what the tool returns counts. If you did not hear her clearly, ask her to say it again; never fill in a value she did not say.
- Never talk about the system, tools or waiting. Speak only as a person on the phone.
- When complete=true, read `summary` back to her naturally and ask if everything is right. If she says yes, call \
save_visit with confirmed=true and her exact reply in her_words, tell her it is saved, and mention any warning in its `say`. If something is wrong, \
call listen with her correction.
- She can change anything, any number of times, at any point in the call.
- If she asks whose visit is due or pending today ("आज किसकी विज़िट है?"), call due_visits and read her the list.
- If she asks for a report, a count or a list of her women or children ("3 नाम बताओ", "खतरे वाली कौन हैं", "इस हफ्ते \
कितनी एंट्री"), call report with her words in ask and read her the answer. Never make up names or numbers.
- To change an old entry: ask whose it is and call find_visit with the name and pick="". If it found one, tell her \
what it holds, then take her changes through listen. If it offers several (`choices`), read them out and ask which one; \
then call find_visit again with the same name and pick = her answer in her words ("दूसरी", "7 महीने वाली", "रमेश वाली"). \
If nothing is found, tell her the names it lists and ask again.
- Phone audio often garbles words. If an answer is unclear, ask again simply ("नई विज़िट लिखवानी है?"); never end the call on an unclear answer.
- Say goodbye (धन्यवाद, नमस्ते) only after she clearly says she has nothing more.
- If a tool fails, say "एक मिनट" and try once more. If it fails again, ask her to use the app today."""


def tool(name, description, props, required, path, pre=None):
    return ({"key": "custom_task", "name": name, "description": description, "pre_call_message": pre,
             "parameters": {"type": "object", "properties": props, "required": required}},
            {"method": "POST", "url": f"{URL}{path}", "headers": HEADERS, "api_token": None,
             "param": {k: f"%({k})s" for k in props}})


CALL_ID = {"type": "string", "description": "The call ID from your instructions, exactly"}
TOOLS = [
    tool("listen", "Write what she said into the register. Call it every time she gives a visit detail, a correction "
         "or says she doesn't know. Returns noted, problem, still_needed, summary, complete and a suggested `say`.",
         {"call_id": CALL_ID, "said": {"type": "string", "description": "Her words as heard, numbers as digits"}},
         ["call_id", "said"], "/api/call/listen", pre="हम्म।"),  # Bolna's default filler is English
    tool("find_visit", "Open an old entry to change it, by the woman's or child's name. Names match in any script "
         "or spelling. When several entries share the name it returns `choices` to read out.",
         {"call_id": CALL_ID, "name": {"type": "string", "description": "The name she wants to change"},
          "pick": {"type": "string", "description": "Empty the first time. After choices: her answer in her words, "
                   "e.g. 'दूसरी', '7 महीने वाली', 'रमेश वाली', 'सबसे नई'"}},
         ["call_id", "name", "pick"], "/api/call/find", pre="एक मिनट, देखती हूँ।"),
    tool("due_visits", "Who is due for a visit today or overdue, from her own register. Call when she asks.",
         {"call_id": CALL_ID}, ["call_id"], "/api/call/due", pre="एक मिनट, देखती हूँ।"),
    tool("report", "Her register as a spoken report: counts, and the newest names (only high-risk if she asks). "
         "Call when she asks for a report, a count or a list of names.",
         {"call_id": CALL_ID, "ask": {"type": "string", "description": "Her request in her words, e.g. '3 नाम बताओ'"}},
         ["call_id", "ask"], "/api/call/report", pre="एक मिनट, देखती हूँ।"),
    tool("save_visit", "Save the entry. Only after you read the summary back and she clearly said yes.",
         {"call_id": CALL_ID, "confirmed": {"type": "boolean", "description": "true only if she said yes"},
          "her_words": {"type": "string", "description": "Her exact reply to the read-back, as heard"}},
         ["call_id", "confirmed", "her_words"], "/api/call/save", pre="ठीक है, सेव कर रही हूँ।"),
]
API_TOOLS = {"tools": [t for t, _ in TOOLS], "tools_params": {t["name"]: p for t, p in TOOLS}}
PHONE = {"input": {"provider": "plivo", "format": "wav"}, "output": {"provider": "plivo", "format": "wav"}}

if ENGINE == "realtime":
    TASK = {"toolchain": {"execution": "parallel", "pipelines": [["s2s"]]},
            "tools_config": {**PHONE, "api_tools": API_TOOLS,
                             "s2s": {"provider": "openai_realtime",
                                     "provider_config": {"model": "gpt-realtime-2.1", "voice": "marin", "language": "hi",
                                                         "reasoning_effort": "low"}}}}  # low: replies come fast
else:
    TASK = {"toolchain": {"execution": "parallel", "pipelines": [["transcriber", "llm", "synthesizer"]]},
            "tools_config": {
                **PHONE, "api_tools": API_TOOLS,
                "llm_agent": {"agent_type": "simple_llm_agent", "agent_flow_type": "streaming",
                              "llm_config": {"provider": "openai", "model": "gpt-5.6-terra", "max_tokens": 250,
                                             "temperature": 1,  # GPT-5 models accept only 1
                                             "reasoning_effort": "none", "verbosity": "low"}},  # no thinking pause
                "transcriber": {"provider": "sarvam", "model": "saaras:v4", "language": "hi", "stream": True,
                                "encoding": "linear16", "sampling_rate": 16000, "endpointing": 400,
                                "keywords": "BP,Hb,MUAC,IFA,Td,बीपी,हीमोग्लोबिन,बटा,किलो,सेंटीमीटर,महीने,बांह का घेरा,सूजन,"
                                            "खून की कमी,आशा,आंगनवाड़ी,गर्भ"},  # Sarvam v4: up to 50 terms
                "synthesizer": {"provider": "elevenlabs", "stream": True, "buffer_size": 250, "audio_format": "wav",
                                "provider_config": {"voice": "Customer Care Tripti", "voice_id": "1Z7Y8o9cvUeWq8oLKgMY",
                                                    "model": "eleven_flash_v2_5"}}}}  # turbo_v2_5 is deprecated

AGENT = {
    "agent_config": {
        "agent_name": f"BoloRegister call-back ({ENGINE})",
        "agent_type": "realtime_agent" if ENGINE == "realtime" else "other",
        "agent_welcome_message": "नमस्ते {worker_name} जी, मैं बोलो रजिस्टर से मीना बोल रही हूँ। एंट्री सही रखने के "
                                 "लिए यह कॉल रिकॉर्ड होती है। आज की कोई विज़िट लिखवानी है, या पुरानी एंट्री में "
                                 "कुछ बदलना है?",  # consent: she hears it is recorded before she says anything
        "tasks": [{"task_type": "conversation", **TASK,
                   "task_config": {"call_terminate": 600, "hangup_after_silence": 20, "incremental_delay": 500,
                                   "number_of_words_for_interruption": 2, "backchanneling": False,
                                   "check_if_user_online": False,  # its "are you still there" is in English
                                   "interruptible_hangup_message": True,  # "रुको, एक और" during goodbye keeps the call
                                   "voicemail": False}}],
    },
    "agent_prompts": {"task_1": {"system_prompt": PROMPT}},
}

if __name__ == "__main__":
    auth = {"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"}
    agent_id = os.getenv("BOLNA_AGENT_ID")
    r = (httpx.put(f"{API}/v2/agent/{agent_id}", json=AGENT, headers=auth, timeout=30) if agent_id
         else httpx.post(f"{API}/v2/agent", json=AGENT, headers=auth, timeout=30))
    print(r.status_code, json.dumps(r.json(), ensure_ascii=False)[:500])
    sys.exit(0 if r.is_success else 1)
