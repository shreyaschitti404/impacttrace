
from sklearn.feature_extraction.text import TfidfVectorizer


class IncidentTextSimilarity:
    """
    Learns TF-IDF representations from incident messages
    and measures their cosine similarity.

    This is unsupervised text similarity, not root-cause prediction.
    """

    def __init__(self, threshold=0.30):
        if not 0 <= threshold <= 1:
            raise ValueError("threshold must be between 0 and 1")

        self.threshold = threshold

        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            max_features=5000,
            sublinear_tf=True,
            token_pattern=r"(?u)\b[a-zA-Z0-9_]{2,}\b"
        )

        self.enabled = False
        self.fit_message_count = 0
        self._vectors = {}

    def fit(self, messages):
        cleaned = [
            str(message).strip()
            for message in messages
            if message is not None and str(message).strip()
        ]

        self.fit_message_count = len(cleaned)

        unique_messages = list(dict.fromkeys(cleaned))

        if len(unique_messages) < 2:
            return self

        try:
            matrix = self.vectorizer.fit_transform(unique_messages)
        except ValueError:
            return self

        if matrix.shape[1] == 0:
            return self

        self._vectors = {
            message: matrix[index]
            for index, message in enumerate(unique_messages)
        }

        self.enabled = True

        return self

    def _get_vector(self, message):
        message = str(message).strip()

        if not message:
            return None

        if message not in self._vectors:
            self._vectors[message] = self.vectorizer.transform(
                [message]
            )

        return self._vectors[message]

    def similarity(self, message_a, message_b):
        if not self.enabled:
            return 0.0

        vector_a = self._get_vector(message_a)
        vector_b = self._get_vector(message_b)

        if vector_a is None or vector_b is None:
            return 0.0

        if vector_a.nnz == 0 or vector_b.nnz == 0:
            return 0.0

        # TF-IDF vectors are L2-normalized by default.
        # Their dot product gives cosine similarity.
        return float(vector_a.multiply(vector_b).sum())

    def is_similar(self, message_a, message_b):
        return (
            self.similarity(message_a, message_b)
            >= self.threshold
        )
