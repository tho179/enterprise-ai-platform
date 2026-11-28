from app.knowledge_graph.extract import pages_to_nodes

TOC = """Table of Contents
1. Introduction ........................................ 1
2. Authenticator Assurance Levels ...................... 4
3. Authenticator and Verifier Requirements ............. 9"""

BODY = """1. Introduction
This section is informative. Memorized secrets are called passwords.
2. Authenticator Assurance Levels
Verifiers shall not impose composition rules for passwords."""


def test_content_after_a_contents_page_is_kept_without_vietnamese_headings():
    nodes = pages_to_nodes([
        {"page": 1, "text": "NIST Special Publication 800-63B"},
        {"page": 2, "text": TOC},
        {"page": 3, "text": BODY},
    ])
    kept = [node for node in nodes if not node.get("is_garbage")]
    assert any("composition rules" in node["text"] for node in kept)
    assert all("....." not in node["text"] for node in kept)


def test_a_contents_page_spanning_two_pages_is_still_dropped():
    nodes = pages_to_nodes([
        {"page": 1, "text": TOC},
        {"page": 2, "text": "4. Session Management ............................ 40"},
        {"page": 3, "text": BODY},
    ])
    dropped = [node for node in nodes if node.get("is_garbage")]
    assert any("Session Management" in node["text"] for node in dropped)
    assert any("composition rules" in node["text"] for node in nodes if not node.get("is_garbage"))
