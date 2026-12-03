import httpx


def main():
    base = "http://127.0.0.1:8000"
    with httpx.Client(timeout=10) as client:
        health = client.get(f"{base}/health")
        health.raise_for_status()
        answer = client.post(
            f"{base}/ask",
            json={
                "question": "Що є основною структурною одиницею живих організмів?",
                "documents": [{"title": "Лекція 1", "content": "Клітина є основною структурною одиницею живих організмів."}],
                "user_id": "smoke",
            },
            headers={"Idempotency-Key": "smoke-001"},
        )
        answer.raise_for_status()
        print("health:", health.json())
        print("answer:", answer.json()["answer"]["summary"])


if __name__ == "__main__":
    main()
