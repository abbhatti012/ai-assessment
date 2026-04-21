import pytest
from app.services.chunker import TextChunker


def test_basic_split():
    chunker = TextChunker(chunk_size=5, overlap=1)
    text = "one two three four five six seven eight nine"
    chunks = chunker.split(text)
    assert len(chunks) > 1
    assert chunks[0] == "one two three four five"


def test_overlap():
    chunker = TextChunker(chunk_size=4, overlap=2)
    text = "a b c d e f g h"
    chunks = chunker.split(text)
    # Second chunk should start 2 words after first chunk start
    assert chunks[1].startswith("c d")


def test_empty_text():
    chunker = TextChunker()
    assert chunker.split("") == []
    assert chunker.split("   ") == []


def test_short_text_single_chunk():
    chunker = TextChunker(chunk_size=100, overlap=10)
    text = "hello world"
    chunks = chunker.split(text)
    assert len(chunks) == 1
    assert chunks[0] == "hello world"
