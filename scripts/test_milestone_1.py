from backend.gateway.llm_gateway import get_gateway

def main():
    gw = get_gateway()
    prompt = [{"role": "user", "content": "Define SOC 2 Type II compliance in one sentence."}]

    print("\n--- Test 1: First Call (Cache Miss)---")
    r1 = gw.complete(messages=prompt, tier="fast-tier", use_cache=True)
    print(f"Answer: {r1.content}")
    print(f"Model : {r1.model_used} | Cache Hit: {r1.cache_hit} | Latency: {r1.latency_ms:.1f}ms | Cost: ${r1.cost_usd:.6f}")

    print("\n--- Test 2: Identical Call (Redis Cache Hit) ---")
    r2 = gw.complete(messages=prompt, tier="fast-tier", use_cache=True)
    print(f"Answer: {r2.content}")
    print(f"Model: {r2.model_used} | Cache Hit: {r2.cache_hit} | Latency: {r2.latency_ms:.1f}ms | Cost: ${r2.cost_usd:.6f}")
    
    print("\n--- Test 3: Automatic Fallback (Broken Primary -> Working Backup )----")
    r3 = gw.complete(
        messages=[{"role":"user", "content": "Reply with exactly: FALLBACK_OK"}],
        tier="broken-primary",
        use_cache=False,
    )

    print(f"Answer: {r3.content}")
    print(f"Recovered via Model: {r3.model_used}")

if __name__=="__main__":
    main()