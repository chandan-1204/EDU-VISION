from app.ai.generator import Generator

generator = Generator()

context = """
Computer Vision is a field of Artificial Intelligence
that enables computers to understand images.
"""

answer = generator.generate(
    question="What is Computer Vision?",
    context=context,
)

print(answer)