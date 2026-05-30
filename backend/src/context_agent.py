import numpy as np

class ContextAgent:
    def __init__(self, window_size=5, decay=0.85, threshold=0.5):
        self.window_size = window_size
        self.decay = decay
        self.threshold = threshold
        self.history = []

        self.escalation_factor = 0

    def update(self, threat_score):
        self.history.append(threat_score)

        if len(self.history) > self.window_size:
            self.history.pop(0)

        # Weighted memory average
        weights = np.array([self.decay ** i for i in range(len(self.history))])[::-1]
        memory_avg = np.sum(np.array(self.history) * weights) / np.sum(weights)

        # Frequency of bad messages
        freq = np.mean(np.array(self.history) > self.threshold)

        # Escalation logic
        if threat_score > self.threshold:
            self.escalation_factor += 0.1
        else:
            self.escalation_factor *= 0.9

        risk = (
            0.5 * threat_score +
            0.3 * memory_avg +
            0.2 * self.escalation_factor
        )

        risk *= (1 + freq * 0.3)

        return min(risk, 1.0)