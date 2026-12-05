"""Assemble the print edition source from rut_gon/chuong_1..6.md.

Citations are written as [@key] (several: "[@a], [@b]"). They are numbered in
order of first appearance, as IEEE style asks, replaced by [n], and the list
TÀI LIỆU THAM KHẢO is added at the end. build_do_an_form.py turns every [n]
into a link to its entry.

    python tools/build_rut_gon.py            # -> rut_gon_chuong_2_6.md
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
CHAPTERS = [BASE / "rut_gon" / f"chuong_{n}.md" for n in range(1, 7)]
OUT = BASE / "rut_gon_chuong_2_6.md"
APPENDIX = BASE / "rut_gon" / "phu_luc.md"
CITE = re.compile(r"\[@([a-z0-9_]+)\]")

# IEEE style, title in italics as the faculty asks. Every cited work has a link that opens
# (checked 05/12/2026): the paper's PDF or abstract page, a specification or a web page.
REFERENCES = {
    # architecture and software engineering
    "uml": "Object Management Group, *OMG Unified Modeling Language (OMG UML), Version 2.5.1*, tài liệu số formal/2017-12-05, Needham, MA, USA: OMG, 2017. [Trực tuyến]. Địa chỉ: https://www.omg.org/spec/UML/2.5.1/PDF (truy cập ngày 05/12/2026).",
    "jwt": "M. Jones, J. Bradley, and N. Sakimura, \"JSON Web Token (JWT),\" RFC 7519, Internet Engineering Task Force, May 2015.",
    "bcrypt": "N. Provos and D. Mazières, \"A future-adaptable password scheme,\" in *Proc. USENIX Annual Technical Conference, FREENIX Track*, Monterey, CA, USA, 1999, pp. 81–91.",
    "newman": "S. Newman, *Building Microservices: Designing Fine-Grained Systems*, 2nd ed. Sebastopol, CA, USA: O'Reilly Media, 2021.",
    "evans": "E. Evans, *Domain-Driven Design: Tackling Complexity in the Heart of Software*. Boston, MA, USA: Addison-Wesley, 2003.",
    "richardson": "C. Richardson, *A pattern language for microservices* (các mẫu Database per service, API gateway, Transactional outbox), Microservice Architecture. [Trực tuyến]. Địa chỉ: https://microservices.io/patterns/index.html (truy cập ngày 05/12/2026).",
    "amqp": "AMQP Working Group, \"AMQP: Advanced Message Queuing Protocol, protocol specification, version 0-9-1,\" Nov. 2008.",
    "kleppmann": "M. Kleppmann, *Designing Data-Intensive Applications*. Sebastopol, CA, USA: O'Reilly Media, 2017.",
    "oose": "I. Jacobson, M. Christerson, P. Jonsson, and G. Övergaard, *Object-Oriented Software Engineering: A Use Case Driven Approach*. Wokingham, U.K.: Addison-Wesley, 1992.",
    "fowler": "M. Fowler, *Patterns of Enterprise Application Architecture*. Boston, MA, USA: Addison-Wesley, 2002.",
    "silberschatz": "A. Silberschatz, H. F. Korth, and S. Sudarshan, *Database System Concepts*, 7th ed. New York, NY, USA: McGraw-Hill, 2019.",
    "hnsw": "Y. A. Malkov and D. A. Yashunin, \"Efficient and robust approximate nearest neighbor search using hierarchical navigable small world graphs,\" *IEEE Trans. Pattern Anal. Mach. Intell.*, vol. 42, no. 4, pp. 824–836, 2020.",
    "cypher": "N. Francis et al., \"Cypher: An evolving query language for property graphs,\" in *Proc. 2018 Int. Conf. Management of Data (SIGMOD)*, Houston, TX, USA, 2018, pp. 1433–1445.",
    # retrieval and deep learning
    "manning": "C. D. Manning, P. Raghavan, and H. Schütze, *Introduction to Information Retrieval*. Cambridge, U.K.: Cambridge University Press, 2008.",
    "bm25": "S. Robertson and H. Zaragoza, \"The probabilistic relevance framework: BM25 and beyond,\" *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, pp. 333–389, 2009.",
    "goodfellow": "I. Goodfellow, Y. Bengio, and A. Courville, *Deep Learning*. Cambridge, MA, USA: MIT Press, 2016.",
    "adam": "D. P. Kingma and J. Ba, \"Adam: A method for stochastic optimization,\" in *Proc. 3rd Int. Conf. Learning Representations (ICLR)*, San Diego, CA, USA, 2015.",
    "vaswani": "A. Vaswani et al., *Attention is all you need*, in Advances in Neural Information Processing Systems 30 (NIPS 2017), Long Beach, CA, USA, 2017, pp. 5998–6008. [Trực tuyến]. Địa chỉ: https://papers.nips.cc/paper/7181-attention-is-all-you-need.pdf (truy cập ngày 05/12/2026).",
    "devlin": "J. Devlin, M.-W. Chang, K. Lee, and K. Toutanova, \"BERT: Pre-training of deep bidirectional transformers for language understanding,\" in *Proc. NAACL-HLT 2019*, Minneapolis, MN, USA, 2019, pp. 4171–4186.",
    "sbert": "N. Reimers and I. Gurevych, *Sentence-BERT: Sentence embeddings using Siamese BERT-networks*, in Proc. EMNLP-IJCNLP 2019, Hong Kong, China, 2019, pp. 3982–3992. [Trực tuyến]. Địa chỉ: https://aclanthology.org/D19-1410.pdf (truy cập ngày 05/12/2026).",
    "dpr": "V. Karpukhin et al., \"Dense passage retrieval for open-domain question answering,\" in *Proc. EMNLP 2020*, 2020, pp. 6769–6781.",
    "infonce": "A. van den Oord, Y. Li, and O. Vinyals, \"Representation learning with contrastive predictive coding,\" arXiv:1807.03748, 2018.",
    "e5": "L. Wang et al., \"Text embeddings by weakly-supervised contrastive pre-training,\" arXiv:2212.03533, 2022.",
    "me5": "L. Wang, N. Yang, X. Huang, L. Yang, R. Majumder, and F. Wei, *Multilingual E5 text embeddings: A technical report*, arXiv:2402.05672, 2024. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2402.05672 (truy cập ngày 05/12/2026).",
    "monobert": "R. Nogueira and K. Cho, \"Passage re-ranking with BERT,\" arXiv:1901.04085, 2019.",
    "sentencepiece": "T. Kudo and J. Richardson, \"SentencePiece: A simple and language independent subword tokenizer and detokenizer for neural text processing,\" in *Proc. EMNLP 2018: System Demonstrations*, Brussels, Belgium, 2018, pp. 66–71.",
    "xlmr": "A. Conneau et al., \"Unsupervised cross-lingual representation learning at scale,\" in *Proc. 58th Annu. Meeting of the Association for Computational Linguistics (ACL)*, 2020, pp. 8440–8451.",
    "minilm": "W. Wang, F. Wei, L. Dong, H. Bao, N. Yang, and M. Zhou, \"MiniLM: Deep self-attention distillation for task-agnostic compression of pre-trained transformers,\" in *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*, 2020, pp. 5776–5788.",
    "mmarco": "L. Bonifacio, V. Jeronymo, H. Q. Abonizio, I. Campiotti, M. Fadaee, R. Lotufo, and R. Nogueira, *mMARCO: A multilingual version of the MS MARCO passage ranking dataset*, arXiv:2108.13897, 2021. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2108.13897 (truy cập ngày 05/12/2026).",
    "bkai": "BKAI Research Center, Đại học Bách khoa Hà Nội, *vietnamese-bi-encoder* (thẻ mô hình), Hugging Face. [Trực tuyến]. Địa chỉ: https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder (truy cập ngày 05/12/2026).",
    "phobert": "D. Q. Nguyen and A. T. Nguyen, \"PhoBERT: Pre-trained language models for Vietnamese,\" in *Findings of the Association for Computational Linguistics: EMNLP 2020*, 2020, pp. 1037–1042.",
    # knowledge graphs and RAG
    "rag": "P. Lewis et al., *Retrieval-augmented generation for knowledge-intensive NLP tasks*, in Advances in Neural Information Processing Systems 33 (NeurIPS 2020), 2020, pp. 9459–9474. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2005.11401 (truy cập ngày 05/12/2026).",
    "aima": "S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed. Hoboken, NJ, USA: Pearson, 2020.",
    "ragsurvey": "Y. Gao et al., \"Retrieval-augmented generation for large language models: A survey,\" arXiv:2312.10997, 2023.",
    "kgsurvey": "A. Hogan et al., *Knowledge graphs*, ACM Computing Surveys, vol. 54, no. 4, Art. no. 71, 2021. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2003.02320 (truy cập ngày 05/12/2026).",
    "graphrag": "D. Edge et al., *From local to global: A graph RAG approach to query-focused summarization*, arXiv:2404.16130, 2024. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2404.16130 (truy cập ngày 05/12/2026).",
    "lightrag": "Z. Guo, L. Xia, Y. Yu, T. Ao, and C. Huang, \"LightRAG: Simple and fast retrieval-augmented generation,\" in *Findings of the Association for Computational Linguistics: EMNLP 2025*, Suzhou, China, 2025, pp. 10746–10761.",
    "rovo": "Atlassian, \"Use Rovo to search for answers,\" Confluence Cloud Support. [Online]. Available: https://support.atlassian.com/confluence-cloud/docs/use-atlassian-intelligence-to-search-for-answers/ (accessed Dec. 4, 2026).",
    "notionqa": "Notion Labs, \"Understanding how Q&A finds answers can help you get better results,\" Notion Help Center. [Online]. Available: https://www.notion.com/help/guides/understanding-how-q-and-a-finds-answers-can-help-you-get-better-results (accessed Dec. 4, 2026).",
    "dify": "LangGenius, \"Introducing hybrid search and rerank to improve the retrieval accuracy of the RAG system,\" Dify Blog. [Online]. Available: https://dify.ai/blog/hybrid-search-rerank-rag-improvement (accessed Dec. 4, 2026).",
    "anythingllm": "Mintplex Labs, \"AnythingLLM,\" GitHub repository. [Online]. Available: https://github.com/Mintplex-Labs/anything-llm (accessed Dec. 4, 2026).",
    "tesseract": "R. Smith, \"An overview of the Tesseract OCR engine,\" in *Proc. 9th Int. Conf. Document Analysis and Recognition (ICDAR)*, Curitiba, Brazil, 2007, pp. 629–633.",
    "rrf": "G. V. Cormack, C. L. A. Clarke, and S. Büttcher, *Reciprocal rank fusion outperforms Condorcet and individual rank learning methods*, in Proc. 32nd Int. ACM SIGIR Conf. Research and Development in Information Retrieval, Boston, MA, USA, 2009, pp. 758–759. [Trực tuyến]. Địa chỉ: https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf (truy cập ngày 05/12/2026).",
    "lostmiddle": "N. F. Liu et al., \"Lost in the middle: How language models use long contexts,\" *Transactions of the Association for Computational Linguistics*, vol. 12, pp. 157–173, 2024.",
    "gruber": "T. R. Gruber, \"A translation approach to portable ontology specifications,\" *Knowledge Acquisition*, vol. 5, no. 2, pp. 199–220, 1993.",
    "broder": "A. Z. Broder, \"On the resemblance and containment of documents,\" in *Proc. Compression and Complexity of SEQUENCES 1997*, Salerno, Italy, 1997, pp. 21–29.",
    "levenshtein": "V. I. Levenshtein, \"Binary codes capable of correcting deletions, insertions, and reversals,\" *Soviet Physics Doklady*, vol. 10, no. 8, pp. 707–710, 1966.",
    "zadeh": "L. A. Zadeh, \"Fuzzy sets,\" *Information and Control*, vol. 8, no. 3, pp. 338–353, 1965.",
    # agents, learning, LLM safety and evaluation
    "react": "S. Yao et al., \"ReAct: Synergizing reasoning and acting in language models,\" in *Proc. 11th Int. Conf. Learning Representations (ICLR)*, Kigali, Rwanda, 2023.",
    "injection": "K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, and M. Fritz, \"Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection,\" in *Proc. 16th ACM Workshop on Artificial Intelligence and Security (AISec)*, Copenhagen, Denmark, 2023, pp. 79–90.",
    "sutton": "R. S. Sutton and A. G. Barto, *Reinforcement Learning: An Introduction*, 2nd ed. Cambridge, MA, USA: MIT Press, 2018.",
    "ucb": "P. Auer, N. Cesa-Bianchi, and P. Fischer, *Finite-time analysis of the multiarmed bandit problem*, Machine Learning, vol. 47, no. 2–3, pp. 235–256, 2002. [Trực tuyến]. Địa chỉ: https://homes.di.unimi.it/~cesabian/Pubblicazioni/ml-02.pdf (truy cập ngày 05/12/2026).",
    "llmjudge": "L. Zheng et al., \"Judging LLM-as-a-judge with MT-Bench and Chatbot Arena,\" in *Advances in Neural Information Processing Systems 36 (NeurIPS 2023), Datasets and Benchmarks Track*, New Orleans, LA, USA, 2023.",
    "ragas": "S. Es, J. James, L. Espinosa-Anke, and S. Schockaert, \"RAGAS: Automated evaluation of retrieval augmented generation,\" in *Proc. 18th Conf. European Chapter of the Association for Computational Linguistics: System Demonstrations*, St. Julian's, Malta, 2024, pp. 150–158.",
}


def main() -> None:
    text = "\n".join(path.read_text(encoding="utf-8").rstrip("\n") + "\n" for path in CHAPTERS)
    appendix_keys = CITE.findall(APPENDIX.read_text(encoding="utf-8")) if APPENDIX.exists() else []
    if appendix_keys:
        sys.exit(f"cite in the chapters, not in the appendix: {appendix_keys}")
    order: list[str] = []
    for key in CITE.findall(text):
        if key not in REFERENCES:
            sys.exit(f"unknown citation [@{key}]")
        if key not in order:
            order.append(key)
    unused = sorted(set(REFERENCES) - set(order))
    if unused:
        print("not cited (left out):", ", ".join(unused))
    number = {key: i for i, key in enumerate(order, 1)}
    text = CITE.sub(lambda m: f"[{number[m.group(1)]}]", text)
    refs = "\n\n".join(f"[{number[key]}] {REFERENCES[key]}" for key in order)
    text = text.rstrip("\n") + "\n\n# TÀI LIỆU THAM KHẢO\n\n" + refs + "\n"
    if APPENDIX.exists():   # PHỤ LỤC comes after the references
        text += "\n<!-- PAGEBREAK -->\n\n" + APPENDIX.read_text(encoding="utf-8").rstrip("\n") + "\n"
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(order)} references")


if __name__ == "__main__":
    main()
