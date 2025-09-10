import os
from dotenv import load_dotenv

load_dotenv()

from smolagents import CodeAgent, OpenAIServerModel, tool, GradioUI
from embeddings import search_similar_content

def retrieve(query: str) -> str:
    """
    Retrieves and formats similar content based on the provided query.

    This function performs a similarity search using the 'search_similar_content' function
    to find up to 5 most relevant content pieces matching the input query. It then formats
    the results into a structured string for easy reading and further processing by the agent.

    The search leverages embeddings to find semantically similar content, making it useful
    for retrieving relevant information from a knowledge base or document collection.

    Args:
        query (str): The search query string. Should be a descriptive phrase, sentence,
                     or keywords describing the desired content. For best results, use
                     natural language queries that clearly express the information need.
                     Examples: "machine learning algorithms", "history of artificial intelligence".

    Returns:
        str: A formatted string containing the search results. Results are separated by
             double newlines ('\n\n'). Each result block follows this exact format:
             "Source: {url}\nSimilarity: {sim}\n{content}"
             where:
             - url: The source URL of the content
             - sim: Similarity score (float between 0 and 1, higher is more similar)
             - content: The actual content snippet or text

             If no results are found, returns an empty string.

    Raises:
        Any exceptions propagated from 'search_similar_content', such as:
        - ConnectionError: If unable to connect to the search backend
        - ValueError: If the query format is invalid
        - RuntimeError: If the search service is unavailable

    Note:
        This function is designed to be used as a tool in smolagents workflows.
        The limit of 5 results is fixed to balance information richness with response length.
        For debugging, the function relies on any logging within 'search_similar_content'.

    Example:
        >>> result = retrieve("quantum computing basics")
        >>> print(result)
        Source: https://example.com/quantum
        Similarity: 0.92
        Quantum computing uses quantum mechanics principles...

        Source: https://example.com/physics
        Similarity: 0.87
        Quantum mechanics fundamentals applied to computing...
    """
    results = search_similar_content(query, limit=5)
    formatted_results = [
        f"Source: {url}\nSimilarity: {sim}\n{content}"
        for url, content, sim in results
    ]
    return "\n\n".join(formatted_results)


model = OpenAIServerModel(
    model_id="qwen/qwen3-30b-a3b",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    api_base="https://openrouter.ai/api/v1"
)


agent = CodeAgent(
    tools=[tool(retrieve)],
    model=model,
)


ui = GradioUI(agent)


if __name__ == "__main__":
    ui.launch(share=False, server_port=7861)