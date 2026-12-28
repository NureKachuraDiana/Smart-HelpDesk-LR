
class ProviderUnavailable(Exception):
    pass


class MockProvider:
    def __init__(self, responses=None):
        self.responses = list(responses or [])
        self.calls = 0
        self.prompts = []

    def generate(self, prompt):
        self.calls += 1
        self.prompts.append(prompt)

        if not self.responses:
            raise ProviderUnavailable("No mock response configured.")

        response = self.responses.pop(0)

        if isinstance(response, Exception):
            raise response

        return response
