"""
cli.py
------
Simple interactive CLI to chat with the payment agent.

Run with:
    python cli.py
"""

from agent import Agent


def main():
    print("=" * 60)
    print("   Payment Collection Agent — Interactive Mode")
    print("   Type 'quit' or 'exit' to end the session")
    print("   Type 'reset' to start a new conversation")
    print("=" * 60)
    print()

    agent = Agent()

    # Send empty first message to trigger greeting
    response = agent.next("Hi")
    print(f"Agent: {response['message']}")
    print()

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\nSession ended. Goodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit"):
            print("\nAgent: Thank you for using our service. Goodbye! 😊")
            break

        if user_input.lower() == "reset":
            agent = Agent()
            print("\n--- New session started ---\n")
            response = agent.next("Hi")
            print(f"Agent: {response['message']}")
            print()
            continue

        response = agent.next(user_input)
        print(f"\nAgent: {response['message']}")
        print()


if __name__ == "__main__":
    main()