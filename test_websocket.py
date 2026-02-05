"""
Quick WebSocket test script to verify message processing.
"""
import asyncio
import websockets
import json

async def test_websocket():
    # Use the test tenant token from widget
    token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzZXNzaW9uX2lkIjoiZTc0MmZiZTAtMjBkNS00YjQ4LThlMzAtZTA2YTVkYTEyNDVmIiwidGVuYW50X2lkIjoiMTExMTExMTEtMTExMS0xMTExLTExMTEtMTExMTExMTExMTExIiwiZXhwIjoxNzcwMjE3NzA2LCJpYXQiOjE3NzAxMzEzMDZ9.jYpcYo4nTEDcu7KTVdBV3sRS9vpfmhe150XAXLO7M4A"

    uri = f"ws://localhost:8000/v1/chat/ws?token={token}"

    print(f"Connecting to {uri}...")

    async with websockets.connect(uri) as websocket:
        print("Connected!")

        # Send a test message
        message = {
            "type": "user_message",
            "payload": {
                "content": "Hello, test message",
                "metadata": {}
            }
        }

        print(f"\nSending: {message}")
        await websocket.send(json.dumps(message))
        print("Message sent!")

        # Listen for responses
        print("\nWaiting for responses...\n")
        try:
            while True:
                response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                data = json.loads(response)
                print(f"<- {data['type']}: {data.get('payload', {})}")

                if data['type'] == 'message_complete':
                    print("\nMessage completed successfully!")
                    break
                elif data['type'] == 'error':
                    print(f"\nError occurred: {data['payload']}")
                    break
        except asyncio.TimeoutError:
            print("\nTimeout waiting for response")

if __name__ == "__main__":
    asyncio.run(test_websocket())
