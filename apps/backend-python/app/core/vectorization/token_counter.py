class TokenCounter:
    def count(self, text: str) -> int:
        # Lightweight approximation for local experiments.
        return max(1, len(text) // 4)

