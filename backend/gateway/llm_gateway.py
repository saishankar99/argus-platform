import time
import logging
from dataclasses import dataclass
from typing import Any
from backend.config import get_settings
import litellm
from litellm.caching.caching import Cache
from litellm import Router

logger = logging.getLogger("argus.gateway")
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")

@dataclass
class GatewayResponse:
    content: str
    model_used: str
    latency_ms: float
    cost_usd: float
    cache_hit: bool
    usage: dict[str, Any]

class ArgusLLMGateway:
    def __init__(self, enable_cache: bool = True):
        self.settings = get_settings()
        litellm.suppress_debug_info = True
        litellm.set_verbose = False

        #1. Configure redis cache
        if enable_cache:
            litellm.cache = Cache(
                type="redis",
                host=self.settings.redis_host,
                port=str(self.settings.redis_port),
                ttl=3600, # Cache expires after 1 hour 
            )
            litellm.enable_cache()
            logger.info(
                "Redis cache enabled at %s:%s",
                self.settings.redis_host,
                self.settings.redis_port,
            )
        
        #2. Build dynamic models list based on available API keys
        model_list: list[dict[str,Any]] = []

        if self.settings.GROQ_API_KEY:
            model_list.append({
                "model_name": "fast-tier",
                "litellm_params": {
                    "model": "groq/llama-3.3-70b-versatile",
                    "api_key": self.settings.GROQ_API_KEY,
                }
            })
        
        if self.settings.OPENAI_API_KEY:
            model_list.append({
                "model_name": "smart-tier",
                "litellm_params": {
                    "model": "openai/gpt-4o-mini",
                    "api_key": self.settings.OPENAI_API_KEY
                }
            })
            #Also register for backup if groq is not configured
            model_list.append({
                "model_name": "fast-tier",
                "litellm_params": {
                    "model" : "openai/gpt-4o-mini",
                    "api_key": self.settings.OPENAI_API_KEY,
                }
            })
        
        if self.settings.gemini_api_key:
            target_alias = "smart-tier" if not self.settings.OPENAI_API_KEY else "backup-tier"
            model_list.append({
                "model_name": target_alias,
                "litellm_params" : {
                    "model": "gemini/gemini-2.5-flash",
                    "api_key": self.settings.gemini_api_key
                }
            })

        #Deliberately broken primary to verify fallback behavior in tests
        model_list.append({
            "model_name": "broken-primary",
            "litellm_params": {
                "model": "openai/non-existent-xyz-model",
                "api_key": "sk-invalid-key"
            }
        })

        if len(model_list) < 1:
            raise ValueError("Configure atleast one LLM provider API key in .env file before starting Argus.")
        
        #3. Configure automatic fallbacks

        available_aliases = [m["model_name"] for m in model_list]
        fallback_target = "smart-tier" if "smart-tier" in available_aliases else "fast-tier"
        
        fallbacks = [
            {
                "broken-primary": [fallback_target]
            }
        ]

        if "fast-tier" in available_aliases and "smart-tier" in available_aliases:
            fallbacks.append({
                "fast-tier": ["smart-tier"]
            })
            fallbacks.append({
                "smart-tier": ["fast-tier"]
            })

        self.router = Router(
            model_list = model_list,
            fallbacks = fallbacks,
            num_retires = 1,
            timout = 30,
        )

    def complete(
        self, 
        messages: list[dict[str,str]],
        tier: str = "fast-tier", 
        temperature: float = 0.0,
        use_cache: bool = True,
    ):
        """Direct routed call with fallback, Redis Cache, and cost/latency logging."""
        start = time.perf_counter()
        response = self.router.completion(
            messages = messages,
            model = tier,
            temperature = temperature, 
            cache = use_cache,
        )
        latency_ms = (time.perf_counter() - start) * 1000
        cache_hit = bool(getattr(response, "_hidden_params", {}).get("cache_hit", False))

        try: 
            cost_usd = 0.0 if cache_hit else float(completion_cost(completion_response = response))
        except Exception as e:
            cost_usd = 0.0 
        
        usage = response.usage.model_dump() if getattr(response, "usage", None) else {}
        content = response.choices[0].message.content or ""




        
        

