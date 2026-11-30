from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage


class LLM:
    def __init__(self, model="Gemma3:4b", temperature=1, reasoning=False):
        """
        LLM and its associated actions.
        :param model: The name of the model to be used.
        :param temperature: Temperature of the LLM.
        :param reasoning: Whether to use reasoning traces or not.
        """
        self.model = ChatOllama(
            model=model,
            temperature=temperature,
            reasoning=reasoning
        )

        self.messages = []

    def add_human_message(self, user_text, image_extension="jpg", image_data=None):
        """
        Add the user's message to the chat along with the captured image if available.
        :param user_text: User's response to the LLM.
        :param image_extension: The extension of the image being sent.
        :param image_data: The base64 encoded image data.
        :return: None
        """
        if image_data is None:
            self.messages.append(HumanMessage(
                content = [
                    {
                        "type": "text",
                        "text": user_text
                    }
                ]
            ))

        else:
            self.messages.append(HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": user_text
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/{image_extension};base64,{image_data}"
                        }
                    }
                ]
            ))

    def add_system_message(self, documents=None):
        """
        Add the system message, either the main system prompt or the RAG documents.
        :param documents: RAG documents retrieved earlier.
        :return: None
        """
        if documents is None:
            self.messages.append(SystemMessage(
                content="Be friendly.  Don't use emojis.  If there is an image, it is what you currently see, and you don't need to comment on it unless it's directly relevant to the conversation.  If the user asks to exit, just return the word exit."
            ))
        else:
            self.messages.append(SystemMessage(
                content=f"Response from RAG: {documents}. You do not need to mention that your response is based on the documents."
            ))

    def get_llm_response(self):
        """
        Send the messages to the LLM and add the response to the chat messages.
        :return: The text response from the LLM.
        """
        response = self.model.invoke(self.messages).content
        self.messages.append(AIMessage(content=response))

        return response

