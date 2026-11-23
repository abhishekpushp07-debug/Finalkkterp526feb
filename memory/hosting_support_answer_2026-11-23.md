# Support answer on India-near hosting (asked 2026-11-23, saved word for word)

## Deployment Region & Hosting Options for SitePe

Based on the current Emergent documentation, here are precise answers to your hosting questions:

### 1. **Can Emergent deployments be hosted in India/Asia regions?**
**Not available as a self-service option.** The Knowledge Base does not mention region selection for standard deployments. Dedicated MongoDB clusters are provisioned in **us-central1** regardless of app deployment region. There is no documented option to choose AWS ap-south-1 (Mumbai), Singapore, or other Asia regions on any standard plan.

### 2. **Does Enterprise plan offer region selection?**
**Possibly, but not documented.** The Enterprise plan includes:
- **Dedicated Kubernetes clusters** with full workload isolation
- Custom terms and SLAs
- The ability to choose "a deployment region closer to your users" (mentioned briefly)

**How to request it:**
- Contact: **support@emergent.sh** 
- Or use the "Enterprise inquiry form" (referenced but no direct link provided)
- Enterprise pricing is custom and requires direct discussion with the Emergent team
- No indicative pricing or minimum commitment is published

### 3. **Can production data be migrated if region changes?**
**Not sure / contact support.** The Knowledge Base does not describe region migration procedures, data migration processes, or whether custom domains stay the same during such moves. This would need to be clarified when you contact Enterprise support.

### 4. **If region choice is NOT available, what are the alternatives?**
**Export code via GitHub and self-host:**
- Use **Save to GitHub** (requires Standard plan or above) to export your full codebase
- Deploy on your own AWS Mumbai infrastructure with your own MongoDB Atlas in Mumbai
- **Limitations when self-hosting:**
  - Environment variables and secrets are **deliberately excluded** from GitHub exports (security)
  - You'll need to manually set up: `MONGO_URL`, `DB_NAME`, `REACT_APP_BACKEND_URL`, `CORS_ORIGINS`, and all custom secrets
  - Emergent-managed integrations (managed email, object storage, Universal LLM key) are **not available** when self-hosting
  - You lose Emergent's deployment pipeline, health checks, and managed infrastructure

### 5. **Is redeploying an existing deployment free?**
**Yes, with conditions:**
- **Redeploying (republishing) an existing live app does NOT cost credits** — you only pay the ongoing monthly tier fee
- **Database and secrets are preserved** during redeploy
- First-time deployments and tier upgrades still cost credits
- If your app was previously deleted, redeploying counts as a new deployment and requires credits

---

**Recommended next step:** Contact **support@emergent.sh** with your Job ID and explain that your India-based users are experiencing 200-300ms latency due to us-west-2 hosting. Ask specifically about:
1. Enterprise plan region options (Mumbai/Singapore availability)
2. Migration process and data handling
3. Pricing for dedicated infrastructure in Asia
4. Whether custom domain (sitepe.app) transfers seamlessly
