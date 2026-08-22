from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from models.setting import SystemSetting
from config.settings import settings

class SettingService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_setting(self, key: str, default_value: str = "") -> str:
        """Fetch setting from DB. If not present, fall back to default_value."""
        result = await self.session.get(SystemSetting, key)
        if result:
            return result.value
        return default_value

    async def get_required_channel_id(self) -> str:
        return await self.get_setting("REQUIRED_CHANNEL_ID", settings.REQUIRED_CHANNEL_ID)

    async def get_required_channel_link(self) -> str:
        return await self.get_setting("REQUIRED_CHANNEL_LINK", settings.REQUIRED_CHANNEL_LINK)

    async def get_min_deposit_uzs(self) -> int:
        val = await self.get_setting("MIN_DEPOSIT_UZS", str(settings.MIN_DEPOSIT_UZS))
        try:
            return int(val)
        except ValueError:
            return settings.MIN_DEPOSIT_UZS

    async def get_payment_instructions(self) -> str:
        return await self.get_setting("PAYMENT_INSTRUCTIONS", settings.PAYMENT_INSTRUCTIONS)

    async def get_referral_reward_percent(self) -> int:
        val = await self.get_setting("REFERRAL_REWARD_PERCENT", str(settings.REFERRAL_REWARD_PERCENT))
        try:
            return int(val)
        except ValueError:
            return settings.REFERRAL_REWARD_PERCENT

    async def set_setting(self, key: str, value: str) -> SystemSetting:
        """Set or update setting in DB."""
        setting = await self.session.get(SystemSetting, key)
        if setting:
            setting.value = value
        else:
            setting = SystemSetting(key=key, value=value)
            self.session.add(setting)
        await self.session.commit()
        return setting
