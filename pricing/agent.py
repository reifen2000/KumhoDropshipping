import os
import re
import logging
from typing import Optional
from pydantic import BaseModel, Field
from .models import DiscountRule

logger = logging.getLogger(__name__)

class PricingIntent(BaseModel):
    brand: str = Field(default="", description="The exact tire brand name. E.g. Kumho")
    season: str = Field(default="", description="The season. Allowed values: 'Sommer', 'Winter', 'Ganzjahres', or empty string for all.")
    diameter_min: Optional[int] = Field(default=None, description="Minimum rim diameter in inches.")
    diameter_max: Optional[int] = Field(default=None, description="Maximum rim diameter in inches.")
    operation_type: str = Field(description="Must be exactly 'PERCENTAGE' or 'FIXED_AMOUNT'")
    operation_direction: str = Field(description="Must be exactly 'DISCOUNT' or 'MARKUP'")
    application_target: str = Field(default="KB_PRICE", description="Must be exactly 'KB_PRICE' or 'NET_COST'. Map list price to KB_PRICE. Map purchase price or net cost to NET_COST.")
    amount: float = Field(description="The numerical value. E.g., for 5%, output 5.0. For 10€, output 10.0.")
    priority: int = Field(default=0, description="The priority value if mentioned. Otherwise 0.")

def parse_pricing_command_llm(user_input: str) -> Optional[PricingIntent]:
    """Uses OpenAI Structured Outputs to parse a natural language command into a schema."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.warning("OPENAI_API_KEY not set. Falling back to Regex parsing.")
        return parse_pricing_command_regex(user_input)
        
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        
        system_prompt = (
            "You are an AI assistant for a tire dropshipping platform. "
            "Your job is to parse the user's plain-text sentence into a precise JSON data structure "
            "that defines a pricing rule (markup or discount). "
            "If they specify a single size like '17 inch', set both diameter_min and diameter_max to 17."
        )
        
        completion = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ],
            response_format=PricingIntent,
        )
        
        return completion.choices[0].message.parsed
        
    except Exception as e:
        logger.error(f"OpenAI parsing failed: {e}. Falling back to Regex.")
        return parse_pricing_command_regex(user_input)

def parse_pricing_command_regex(user_input: str) -> Optional[PricingIntent]:
    """A highly primitive deterministic fallback if OpenAI is offline or missing credentials."""
    user_input = user_input.lower()
    
    # Defaults
    brand = ""
    season = ""
    diameter_min = None
    diameter_max = None
    operation_type = "FIXED_AMOUNT"
    operation_direction = "DISCOUNT"
    application_target = "KB_PRICE"
    amount = 0.0
    
    # 1. Detect Brand
    if "kumho" in user_input:
        brand = "Kumho"
        
    # 2. Detect Season
    if "summer" in user_input or "sommer" in user_input:
        season = "Sommer"
    elif "winter" in user_input:
        season = "Winter"
    elif "all season" in user_input or "ganzjahres" in user_input:
        season = "Ganzjahres"
        
    # 3. Detect Amount & Type
    amt_match = re.search(r'(?:%|€|euro)?\s*(\d+(?:\.\d+)?)\s*(?:%|€|euro|percent(?:age)?)?', user_input)
    if amt_match:
        amount = float(amt_match.group(1))
        if "%" in user_input or "percent" in user_input:
            operation_type = "PERCENTAGE"
            
    # 4. Detect Direction
    if "add" in user_input or "markup" in user_input or "increase" in user_input:
        operation_direction = "MARKUP"
        
    # 5. Detect Diameter
    dia_match = re.search(r'(\d{2})\s*(?:inch|zoll|"|\-inch)', user_input)
    if dia_match:
        diameter_min = int(dia_match.group(1))
        diameter_max = int(dia_match.group(1))
        
    # 6. Detect Target
    if "net cost" in user_input or "netcost" in user_input or "purchase price" in user_input:
        application_target = "NET_COST"
        
    if amount > 0:
        return PricingIntent(
            brand=brand,
            season=season,
            diameter_min=diameter_min,
            diameter_max=diameter_max,
            operation_type=operation_type,
            operation_direction=operation_direction,
            application_target=application_target,
            amount=amount,
            priority=0
        )
    return None

def create_rule_from_intent(intent: PricingIntent) -> DiscountRule:
    """Takes the parsed NLP intent and creates an UN-ACTIVATED rule (priority -1 to indicate draft)"""
    rule = DiscountRule(
        brand=intent.brand,
        season=intent.season,
        diameter_min=intent.diameter_min,
        diameter_max=intent.diameter_max,
        operation_type=intent.operation_type,
        operation_direction=intent.operation_direction,
        application_target=intent.application_target,
        discount_percentage=intent.amount,
        priority=-1 # Draft state
    )
    rule.save()
    return rule
