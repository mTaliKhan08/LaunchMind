# QA Stall Troubleshooting Guide

## What Changed
We made several improvements to fix the workflow and add diagnostics:

1. **Fixed Product Agent routing** - Removed CONFIRMATION messages that agents weren't listening for
2. **Added trace logging** - Now you can see every message being sent and received
3. **Added CEO state tracking** - CEO now logs which agent results it has received
4. **Created diagnostic test** - A focused test to identify exactly where the stall occurs

## How to Run Diagnostics

### Option 1: Run the Main System with Enhanced Logging

```bash
# In the LaunchMind directory (with venv activated)
python main.py --idea "A mobile app that connects students with local tutors"
```

Look for these patterns in the output:

#### ✅ What should happen:
```
[product] Product agent standing by for tasks...
[product] Received TASK from ceo
[CEO] Received RESULT from product
[CEO] [MSG #1] Current state - product: ✓, engineer: ⏳, marketing: ⏳, qa: ⏳
[CEO] Product spec approved. Triggering Parallel execution for Engineer and Marketing.
[TRACE] Message Queue: ceo -> engineer | Type: TASK | Payload keys: [...]
[TRACE] Message Queue: ceo -> marketing | Type: TASK | Payload keys: [...]
[engineer] Received TASK from ceo
[marketing] Received TASK from ceo
[engineer] Build complete...
[marketing] Marketing actions complete...
[CEO] [MSG #2] Current state - product: ✓, engineer: ✓, marketing: ⏳, qa: ⏳
[CEO] [MSG #3] Current state - product: ✓, engineer: ✓, marketing: ✓, qa: ⏳
[CEO] Triggering QA Agent for final review.
[TRACE] Message Queue: ceo -> qa | Type: TASK | Payload keys: [...]
[qa] Received TASK from ceo
[qa] Review complete. Verdict: pass
[CEO] [MSG #4] Current state - product: ✓, engineer: ✓, marketing: ✓, qa: ✓
[CEO] QA Verification Passed! Finalizing project.
```

#### 🔴 If it gets stuck at QA, look for:
```
[qa] QA agent ready for review.
[message_bus] Listening on stream: stream:agent:qa
[CEO] Triggering QA Agent for final review.  # <-- This should appear
[TRACE] Message Queue: ceo -> qa | Type: TASK   # <-- If this doesn't appear, CEO didn't send
[qa] Received TASK from ceo                      # <-- If this doesn't appear, message didn't deliver
```

### Option 2: Run the Focused Diagnostic Test

```bash
# This runs a simplified version focusing on the exact stall point
python test_qa_stall.py
```

This will show you:
- When each agent starts
- Every message being queued
- Every message being received by agents
- Exactly where the flow stops

### Option 3: Check Message Logs

After running, check the message log:

```bash
# List recent log files
ls -lrt logs/*/

# View the latest message log (replace DATE_TIME with actual folder)
cat logs/A_tool_for_DATE_TIME/A_tool_for_DATE_TIME.json | python -m json.tool | head -100
```

Look for entries showing which agent sent what message.

## Common Stall Scenarios & Fixes

### Scenario 1: QA Never Receives TASK

**Symptom:**
```
[CEO] Triggering QA Agent for final review.  ← This appears
[qa] Received TASK from ceo                  ← But this never appears
```

**Causes:**
1. Message bus delivery issue - try restarting Redis
2. Message corruption  
3. QA agent crashed during initialization

**Fix:**
- Check if Redis is running: `redis-cli ping` should return PONG
- If not running: `redis-server` or use file-backed message bus
- Check system memory and CPU usage

### Scenario 2: CEO Never Calls _trigger_qa()

**Symptom:**
```
[CEO] [MSG #2] Current state - product: ✓, engineer: ✓, marketing: ⏳, qa: ⏳
[CEO] [MSG #3] Current state - product: ✓, engineer: ⏳, marketing: ✓, qa: ⏳
[CEO] Triggering QA Agent for final review.  ← This line never appears
```

**Causes:**
- CEO never received BOTH Engineer AND Marketing results
- One of them failed and didn't send RESULT
- LLM call timed out or failed

**Fix:**
- Check .env for correct API keys
- Verify Engineer and Marketing agents' logs for errors
- Increase LLM timeout if needed
- Check API rate limits

### Scenario 3: Engineer or Marketing Hangs

**Symptom:**
```
[engineer] Received TASK from ceo
[engineer] Building landing page based on product spec...  ← Then stuck
(20 minutes pass with no more messages)
```

**Causes:**
- LLM provider down or rate-limited
- GitHub API call failed
- Email/Slack API call failed
- Local file I/O issue

**Fix:**
- Check provider status (Groq, GitHub, SendGrid API status pages)
- Verify credentials in .env
- Check network connectivity
- Check disk space

... 

### Scenario 4: QA Processes but Results Back to CEO

**Symptom:**
```
[qa] Received TASK from ceo
[qa] Review complete. Verdict: pass
[qa] Review result back to CEO  ← Appears in QA logs
[CEO] Current state - product: ✓, engineer: ✓, marketing: ✓, qa: ⏳  ← But CEO doesn't get it
```

**Causes:**
- Message didn't get delivered from QA to CEO
- CEO's listen loop is stuck or message got dropped

**Fix:**
- Restart the system
- Clear message queue: `rm -rf logs/*/inbox/*`
- Use Redis instead of file-backed bus if available

## Debugging Steps

1. **Add your own print statements** - Edit agents and add `print()` statements to trace execution
   
   Example:
   ```python
   def execute(self, message: AgentMessage):
       print(f"[DEBUG] {self.name} execute() called with message type {message.message_type}")
       # ... rest of method
   ```

2. **Enable DEBUG-level logging** - Add this to main.py before starting:
   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```

3. **Monitor message files in real-time**:
   ```bash
   # In another terminal
   watch -n 1 'ls -la logs/*/inbox/ | tail -20'
   ```

4. **Test individual components** - Use test_workflow.py for isolated testing:
   ```bash
   python test_workflow.py
   ```

## Quick Fixes to Try First

```bash
# 1. Clear old message queue
rm -rf logs/*/

# 2. Restart the system completely
# (Kill any hanging Python processes)
pkill -f python

# 3. Verify configuration
python -c "from config import Config; print('✓ Config loaded')"

# 4. Test LLM connectivity
python -c "from llm_client import LLMClient; c = LLMClient('groq', 'llama-3.3-70b-versatile'); print(c.call('Hello', 'Say hello'))"
```

## Still Stuck?

1. **Check the logs** - look for [TRACE] entries showing message flow
2. **Run test_qa_stall.py** - it will show the exact stall point
3. **Share these logs** - message logs will show exactly where the problem is
4. **Check timestamp alignment** - if sub-agents start running before CEO starts, messages might not connect

## Expected Runtime

- **Product generation**: 5-10 seconds
- **Engineer build**: 10-15 seconds  
- **Marketing copy**: 5-10 seconds
- **QA review**: 10-15 seconds
- **Total**: ~30-50 seconds under normal conditions
- **Max**: 2 minutes before system should timeout

If any phase takes longer than above, the LLM provider is likely slow or rate-limited.

## Configuration to Check

Ensure these are set in `.env`:
- `GROQ_API_KEY*` - All 4 role-specific keys populated
- `GITHUB_TOKEN` - Valid GitHub access token
- `SLACK_BOT_TOKEN` - Valid Slack bot token
- `SENDGRID_API_KEY` - Valid SendGrid API key

If using Redis:
- `REDIS_HOST=localhost`
- `REDIS_PORT=6379`
- Redis server running: `redis-cli ping` → `PONG`
