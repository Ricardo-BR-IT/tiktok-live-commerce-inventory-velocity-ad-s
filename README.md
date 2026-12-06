# TikTok Live-Commerce Inventory Velocity & Ad-Spend Balancer (TIKTOK)

Automates real-time ad-spend throttling by cross-referencing live inventory velocity with TikTok Shop payout margins, preventing overselling and negative-margin ad delivery. It calculates the exact CPA floor per SKU to ensure every live-stream minute maximizes net profit after shipping subsidies.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/tiktok/tiktok-live-commerce-inventory-velocity-ad-s
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/tiktok/tiktok-live-commerce-inventory-velocity-ad-s/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/tiktok/tiktok-live-commerce-inventory-velocity-ad-s`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/tiktok-live-commerce-inventory-velocity-ad-s/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
