# Model Card

## 1. Limitations

What are the limitations or biases in your system?
The test examples are based on 4 documents. It is a limited, small scope of information. It's difficult to make a generalization based on just that.  

## 2. Misuse

Could your AI be misused, and how would you prevent that?
The documents read into the RAG answers could be messed around with and provide the wrong answers. In addition to changes in content, the parsing and chunking into paragraphs could also mess up the RAG. These problems could be resolved by making it harder to edit the RAG or having some guardrail requirements pass before you are able to justify making edits to docs.


## 3. Reliability
What surprised you while testing your AI's reliability?
I'm surprised by how a RAG can add a more "predictable" element to generating responses from an LLM. It's impressive how some sample documents can make a big difference in customizing generated responses. 

## 4. Process
Describe your collaboration with AI during this project. Identify one instance when the AI gave a helpful suggestion and one instance where its suggestion was flawed or incorrect.

AI suggested potentially saving the responses to a json file. That could be useful if I had more samples and didn't want to make repeated calls to Gemini. The data saved could make later analysis more convenient.





