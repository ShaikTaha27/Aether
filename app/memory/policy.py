class MemoryPolicy:

    MIN_IMPORTANCE = 0.4
    MIN_CONFIDENCE = 0.65
    MIN_CONTENT_LENGTH = 30
    MAX_CONTENT_LENGTH = 2000

    def evaluate(self, content, importance, confidence):

        if not isinstance(content, str):
            return False, "Memory content must be text"

        content = content.strip()

        if len(content) < self.MIN_CONTENT_LENGTH:
            return False, "Memory content is too short. "

        if len(content) > self.MAX_CONTENT_LENGTH:
            return False, "Memory content exceeds the size limit."

        if not 0.0 <= importance <= 1.0:
            return False, "Invalid importance score."

        if not 0.0 <= confidence <= 1.0:
            return False, "Invalid confidence score."

        if importance < self.MIN_IMPORTANCE:
            return False, "Memory importance is too low."

        if confidence < self.MIN_CONFIDENCE:
            return False, "Memory confidence is too low."

        return True, "Memory accepted"