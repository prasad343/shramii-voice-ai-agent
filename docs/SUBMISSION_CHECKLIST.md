# Submission checklist — Prasad Patil

The code is published at https://github.com/prasad343/shramii-voice-ai-agent. The demo video is supplied separately.

- [x] LangGraph agents, conditional stateful routing and human handoff
- [x] LangChain structured schema and FAQ retrieval
- [x] Actual PostgreSQL / MongoDB validation and exports
- [x] 8 mandatory cases + 2 extras; 18 verified automated tests
- [x] 10 bilingual JSONL examples
- [x] Architecture flow & one-page integration design (PDF page 2)
- [x] 3-minute narrated walkthrough of executed UI
- [x] Publish source repository
- [ ] Upload demo MP4 to Drive or other review-accessible location
- [x] Generate two real LangSmith share URLs using scripts/share_traces.py --publish
- [ ] Run project yourself and read REVIEW_GUIDE.md
- [ ] Reply to the original Shramii email with full name, repository, video and trace links

## Create GitHub repository
On GitHub, create an empty repository named `shramii-voice-ai-agent` (public only if you are comfortable sharing the assignment; otherwise grant access to the reviewer). Extract the ZIP, then use:

```bash
git init -b main
git add .
git commit -m "Complete Shramii Voice AI Agent assignment"
git remote add origin https://github.com/prasad343/shramii-voice-ai-agent.git
git push -u origin main
```

The submission repository has already been published at the above URL. Do not include credentials or real customer data.

## Reply draft
Hi Team Shramii,

Thank you for the opportunity. Please find my Voice AI Agent assignment submission below.

Full name: Prasad Vijay Patil
Code repository: https://github.com/prasad343/shramii-voice-ai-agent
Demo video: [paste accessible video URL]
Successful LangSmith trace: https://aws.smith.langchain.com/public/bcc0a931-a833-4c3e-9083-42be15e222eb/r
Failed LangSmith trace: https://aws.smith.langchain.com/public/7a85b220-4e63-44d3-bf66-4aebba9c8019/r

The repository includes setup instructions, the architecture and integration design, results for the eight required test cases, PostgreSQL and MongoDB verification evidence, and ten Hindi/English JSONL samples. The simulation uses fictional customer data only.

I would be happy to walk through the approach and implementation during the technical review.

Best regards,
Prasad Vijay Patil
