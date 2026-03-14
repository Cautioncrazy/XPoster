import asyncio
from twscrape import API, gather
from twscrape.logger import set_log_level

class TwitterScraper:
    def __init__(self):
        # We run an isolated event loop for async operations inside Gradio sync functions
        self.api = API()
        set_log_level("INFO")

    async def _add_account(self, username, password, email, email_password):
        await self.api.pool.add_account(username, password, email, email_password)
        await self.api.pool.login_all()
        return f"Successfully added and attempted login for {username}"

    def add_account_sync(self, username, password, email, email_password):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(self._add_account(username, password, email, email_password))
        loop.close()
        return result

    async def _get_accounts(self):
        accounts = await self.api.pool.get_all()
        return [{"username": acc.username, "active": acc.active, "error_msg": acc.error_msg} for acc in accounts]

    def get_accounts_sync(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(self._get_accounts())
        loop.close()
        return result

    async def _scrape_search(self, query, limit=10):
        tweets = await gather(self.api.search(query, limit=limit))
        results = []
        for doc in tweets:
            results.append({
                "id": doc.id,
                "text": doc.rawContent,
                "author": doc.user.username,
                "author_display": doc.user.displayname,
                "created_at": str(doc.date)
            })
        return results

    def scrape_search_sync(self, query, limit=10):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(self._scrape_search(query, limit=limit))
        loop.close()
        return result

scraper = TwitterScraper()
