from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_core.vectorstores import InMemoryVectorStore

class Rag:
    def __init__(self, embeddings_model="nomic-embed-text"):
        self.embeddings = OllamaEmbeddings(
            model=embeddings_model
        )

        self.vector_store = None
        self.retriever = None

    def add_document_to_store(self, doc):
        if self.vector_store is None:
            self.vector_store = InMemoryVectorStore.from_texts(
                [doc],
                embedding=self.embeddings
            )

            self.retriever = self.vector_store.as_retriever(
                search_type="similarity",
                search_kwarfs={"k": 3}
            )
        else:
            self.vector_store.add_texts([doc])

    def retrieve(self, user_input):
        document_texts = []

        if self.retriever is not None:
            retrieved_documents = self.retriever.invoke(user_input)

            for doc in retrieved_documents:
                document_texts.append(doc.page_content)

        return document_texts