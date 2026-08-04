# Model Card

## 1. Limitations

What are the limitations or biases in your system?
The test examples are based on 4 documents. It is a limited, small scope of information. It's difficult to make a generalization based on just a small amount of text. 

## 2. Misuse

Could your AI be misused, and how would you prevent that?
The documents read into the RAG answers could be messed around with and provide the wrong answers. In addition to changes in content, the parsing and chunking into paragraphs could also mess up the RAG. These problems could be resolved by making it harder to edit the RAG or having some guardrail requirements pass before you are able to justify making edits to docs.

Another important feature is adding the ability to say "no." I was surprised how confidence is AI's default. So something that seems obvious like telling AI to say "I don't know" makes a difference in just nipping in the bud non-sensical text. If you don't know, you don't know, it's alright! I was surprised you have to explicitly instruct AI not to make up answers.  

## 3. Reliability

What surprised you while testing your AI's reliability?
I'm surprised by how a RAG can add a more "predictable" element to generating responses from an LLM. It's impressive how some sample documents can make a big difference in customizing generated responses.

## 4. Process

Describe your collaboration with AI during this project. Identify one instance when the AI gave a helpful suggestion and one instance where its suggestion was flawed or incorrect.

I took the previous DocuBot project and chat with Claude about adding a additional tests to evaluate the reliability of the DocuBot. 

A helpful suggestions was potentially saving the responses to a json file. That could be useful if I had more samples and didn't want to make repeated calls to Gemini. The data saved could make later analysis more convenient.

AI incorrectly made calls to the `main.py` script. It couldn't follow the terminal prompt correctly. It thought that mode 2 was the RAG, but that wasn't true 3 was. I'm not sure if it's because I switched to using Haiku on Low Effort mode -- instead of the default Opus model, which burns through too many tokens in one session. 





