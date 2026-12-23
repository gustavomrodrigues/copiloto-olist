import logging

from copiloto_olist.config import Config

logger = logging.getLogger(__name__)


def main() -> None:
    config = Config()
    logging.basicConfig(
        level=config.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logger.info(f"O copiloto iniciou | log_level={config.log_level}")
