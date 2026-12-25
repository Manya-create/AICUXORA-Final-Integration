
import numpy as np


class SimpleLogisticRegression:

    def __init__(self, learning_rate=0.1, epochs=1000):
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.weights = None
        self.bias = 0

    def sigmoid(self, z):
        z = np.clip(z, -500, 500)
        return 1 / (1 + np.exp(-z))

    def fit(self, X, y):

        samples, features = X.shape

        self.weights = np.zeros(features)
        self.bias = 0

        # Give more importance to the minority class
        class_counts = np.bincount(y, minlength=2)

        class_weights = np.array([
            samples / (2 * class_counts[0]),
            samples / (2 * class_counts[1])
        ])

        sample_weights = class_weights[y]

        for epoch in range(self.epochs):

            linear_output = np.dot(X, self.weights) + self.bias

            predictions = self.sigmoid(linear_output)

            errors = (predictions - y) * sample_weights

            dw = np.dot(X.T, errors) / np.sum(sample_weights)
            db = np.sum(errors) / np.sum(sample_weights)

            self.weights -= self.learning_rate * dw
            self.bias -= self.learning_rate * db

            if (epoch + 1) % 100 == 0:
                print("Epoch:", epoch + 1)

        print("Training completed!")

    def predict_proba(self, X):

        linear_output = np.dot(X, self.weights) + self.bias

        return self.sigmoid(linear_output)

    def predict(self, X):

        probabilities = self.predict_proba(X)

        return (probabilities >= 0.5).astype(int)
