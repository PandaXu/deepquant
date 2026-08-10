"""CSI1000 data pipeline + strategy runner."""
import asyncio
import logging
from deepquant_csi1000.data.pipeline import DataPipeline
from deepquant_csi1000.strategy.im_trend import IMTrendStrategy
from deepquant_csi1000.options.surface import VolSurface

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger("csi1000")


async def main():
    gateway_url = "http://127.0.0.1:8889"

    pipeline = DataPipeline(gateway_url)
    strategy = IMTrendStrategy(capital=1_000_000)
    vol_surface = VolSurface()

    def on_tick(tick: dict):
        price = tick.get("last_price", 0)
        volume = tick.get("volume", 0)
        pipeline.on_tick(tick)
        strategy.on_tick(price, volume)
        vol_surface.on_tick(tick)

    def on_factor(factors: dict):
        logger.debug(f"Factors: {factors}")

    def on_signal(signal: str):
        logger.info(f"Signal: {signal}")

    pipeline.on_factor(on_factor)
    pipeline.on_signal(on_signal)

    await pipeline.start()
    logger.info("CSI1000 pipeline started, waiting for ticks...")
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
