### Version: 0.2.0
**Release Date: [25/12/2026]**

**New Feature - Voice Conversation:**

**A) Option to Send a Recording and Get a Spoken Answer:**

1. A new connection, `/voice`, takes a recording and returns the words heard, the answer and its audio.
2. Speech is turned into text on your own computer, for Hindi mixed with English.
3. Answers are written by Claude. OpenAI or Gemini can be chosen in the settings.
4. Answers follow the language of the question, and Hindi is spoken in a male Hindi voice.
5. The conversation is remembered until the connection closes.


**Enhancement - Safety and Reliability:**

1. **Limits on What Is Accepted:**
   a) Recordings can be up to 60 seconds and 5 MB.
   b) A connection that sends too many recordings at once is closed.
   c) Only the app and local tools can open the voice connection from a browser or phone.

2. **Steady Speed:**
   a) Only one recording is turned into text at a time, even after a dropped connection.


**Known Limitations:**

1. Each answer is a paid model call.
2. Turning speech into text can take 10 to 30 seconds on a laptop.
3. The server has no login yet, so it should be used only on your own computer.
4. The conversation is not saved to the database.
5. The speech voices are licensed for non-commercial use only.

We believe this release gives AURA its voice. The app can now ask a question aloud and hear the answer.
