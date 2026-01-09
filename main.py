from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import phonenumbers
from phonenumbers import geocoder, carrier, timezone, shortnumberinfo
import pycountry

app = FastAPI(title="Phone Intelligence API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/lookup")
async def lookup(
    phone: str = Query(...),
    lang: str = Query("en")
):
    try:
        parsed = phonenumbers.parse(phone, None)
        region = phonenumbers.region_code_for_number(parsed) or "ZZ"
        country = pycountry.countries.get(alpha_2=region)

        p_type = phonenumbers.number_type(parsed)
        type_map = {
            phonenumbers.PhoneNumberType.FIXED_LINE: "Fixed line",
            phonenumbers.PhoneNumberType.MOBILE: "Mobile",
            phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "Fixed line or mobile",
            phonenumbers.PhoneNumberType.TOLL_FREE: "Toll free",
            phonenumbers.PhoneNumberType.PREMIUM_RATE: "Premium rate",
            phonenumbers.PhoneNumberType.SHARED_COST: "Shared cost",
            phonenumbers.PhoneNumberType.VOIP: "VoIP",
            phonenumbers.PhoneNumberType.UNKNOWN: "Unknown"
        }
        p_type_str = type_map.get(p_type, "Other")

        short_possible = short_valid = is_emerg = connects_emerg = "N/A"
        if region and region != "ZZ":
            try:
                short_possible = shortnumberinfo.is_possible_short_number_for_region(parsed, region)
                short_valid    = shortnumberinfo.is_valid_short_number_for_region(parsed, region)
                is_emerg       = shortnumberinfo.is_emergency_number(parsed, region)
                connects_emerg = shortnumberinfo.connects_to_emergency_number(parsed, region)
            except:
                pass

        return {
            "is_possible": phonenumbers.is_possible_number(parsed),
            "is_valid": phonenumbers.is_valid_number(parsed),
            "national_number": str(parsed.national_number),
            "country_code": parsed.country_code,
            "region_code": region,
            "country_name": country.name if country else "Unknown",
            "phone_type": p_type_str,
            "geolocation": geocoder.description_for_number(parsed, lang) or "Unknown",
            "carrier": carrier.name_for_number(parsed, lang) or "Unknown",
            "time_zones": ", ".join(timezone.time_zones_for_number(parsed)) or "Unknown",
            "international": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
            "national": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL),
            "e164": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164),
            "short_possible": short_possible,
            "short_valid": short_valid,
            "is_emergency": is_emerg,
            "connects_to_emergency": connects_emerg
        }

    except phonenumbers.NumberParseException as e:
        raise HTTPException(400, f"Invalid number format: {str(e)}")
    except Exception as e:
        raise HTTPException(500, f"Server error: {str(e)}")

@app.get("/")
async def root():
    return {"message": "Phone Intelligence API", "docs": "/docs"}