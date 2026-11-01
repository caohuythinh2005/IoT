"""Loopback-only development MQTT broker; never use this configuration in production."""
import asyncio
from amqtt.broker import Broker


async def main():
    broker = Broker({"listeners":{"default":{"type":"tcp","bind":"127.0.0.1:1883"}},
                     "plugins":{"amqtt.plugins.authentication.AnonymousAuthPlugin":{"allow_anonymous":True}}})
    await broker.start()
    print("Local MQTT broker listening on 127.0.0.1:1883. Press Ctrl+C to stop.", flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await broker.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
