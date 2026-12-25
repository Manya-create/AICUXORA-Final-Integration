
import re
import math
import numpy as np


class SimpleTFIDF:

    def fit_transform(self, documents):

        self.vocabulary = {}
        tokenized_documents = []

        # Step 1: Tokenization
        for document in documents:
            words = re.findall(r"\b\w+\b", str(document).lower())
            tokenized_documents.append(words)

        # Step 2: Create vocabulary
        for words in tokenized_documents:
            for word in words:
                if word not in self.vocabulary:
                    self.vocabulary[word] = len(self.vocabulary)

        total_documents = len(documents)
        total_features = len(self.vocabulary)

        # Step 3: Calculate IDF using training data
        document_frequency = np.zeros(total_features)

        for words in tokenized_documents:
            for word in set(words):
                document_frequency[self.vocabulary[word]] += 1

        self.idf = np.log(
            (1 + total_documents) / (1 + document_frequency)
        ) + 1

        # Step 4: Generate TF-IDF matrix
        return self._create_matrix(tokenized_documents)

    def transform(self, documents):

        tokenized_documents = []

        for document in documents:
            words = re.findall(r"\b\w+\b", str(document).lower())
            tokenized_documents.append(words)

        return self._create_matrix(tokenized_documents)

    def _create_matrix(self, tokenized_documents):

        total_documents = len(tokenized_documents)
        total_features = len(self.vocabulary)

        tfidf_matrix = np.zeros(
            (total_documents, total_features)
        )

        for i, words in enumerate(tokenized_documents):

            if not words:
                continue

            word_counts = {}

            for word in words:
                if word in self.vocabulary:
                    word_counts[word] = word_counts.get(word, 0) + 1

            for word, count in word_counts.items():

                index = self.vocabulary[word]

                tf = count / len(words)

                tfidf_matrix[i, index] = tf * self.idf[index]

            # L2 normalization
            norm = np.linalg.norm(tfidf_matrix[i])

            if norm > 0:
                tfidf_matrix[i] /= norm

        return tfidf_matrix
