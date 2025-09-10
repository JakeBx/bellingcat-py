import pytest
from unittest.mock import patch, MagicMock
from embeddings import search_similar_content

@patch('embeddings.get_session')
@patch('embeddings.generate_embedding')
def test_search_similar_content(mock_generate_embedding, mock_get_session):
    # Mock the query embedding
    mock_generate_embedding.return_value = [0.1, 0.2, 0.3]

    # Mock the session
    mock_session = MagicMock()
    mock_get_session.return_value = mock_session

    # Mock the Embedding objects
    mock_embedding1 = MagicMock()
    mock_embedding1.url = 'url1'
    mock_embedding1.content = 'content1'

    mock_embedding2 = MagicMock()
    mock_embedding2.url = 'url2'
    mock_embedding2.content = 'content2'

    # Mock the row objects
    mock_row1 = MagicMock()
    mock_row1.Embedding = mock_embedding1
    mock_row1.distance = 0.2  # cosine distance

    mock_row2 = MagicMock()
    mock_row2.Embedding = mock_embedding2
    mock_row2.distance = 0.4

    # Mock execute and all
    mock_execute = MagicMock()
    mock_execute.all.return_value = [mock_row1, mock_row2]
    mock_session.execute.return_value = mock_execute

    # Call the function
    result = search_similar_content('test query', limit=2)

    # Assert the results
    assert len(result) == 2
    assert result[0] == ('url1', 'content1', 1 - 0.2 / 2)  # 1 - 0.1 = 0.9
    assert result[1] == ('url2', 'content2', 1 - 0.4 / 2)  # 1 - 0.2 = 0.8