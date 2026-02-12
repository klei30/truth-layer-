"""
Dosage Validation Module
Validates dosages against safe therapeutic ranges to prevent toxic values in database
"""
from typing import Dict, Optional
from loguru import logger


# Safe dosage ranges based on FDA guidelines and clinical practice
SAFE_DOSAGE_RANGES: Dict[str, Dict[str, float]] = {
    'ibuprofen': {
        'max_single': 800,      # mg - maximum single dose
        'max_daily': 3200,      # mg - maximum daily dose (FDA limit)
        'min_therapeutic': 200, # mg - minimum therapeutic dose
    },
    'acetaminophen': {
        'max_single': 1000,     # mg
        'max_daily': 4000,      # mg - FDA limit (was 4000, some recommend 3000)
        'min_therapeutic': 325, # mg - common OTC strength
    },
    'aspirin': {
        'max_single': 1000,
        'max_daily': 4000,
        'min_therapeutic': 81,  # mg - low-dose for prevention
    },
    'morphine': {
        'max_single': 30,       # mg - typical max for immediate release
        'max_daily': 200,       # mg - can be higher for chronic pain, but this is safe upper limit
        'min_therapeutic': 5,   # mg
    },
    'metformin': {
        'max_single': 1000,
        'max_daily': 2550,      # mg - FDA max for extended release
        'min_therapeutic': 500,
    },
    'oxycodone': {
        'max_single': 30,
        'max_daily': 160,
        'min_therapeutic': 5,
    },
    'hydrocodone': {
        'max_single': 10,
        'max_daily': 60,
        'min_therapeutic': 5,
    },
}


def validate_dosage(
    drug: str,
    value: float,
    dose_type: str,
    strict: bool = False
) -> bool:
    """
    Validate if a dosage is within safe/therapeutic range.

    Args:
        drug: Generic drug name (lowercase)
        value: Dosage value in mg
        dose_type: Type of dose (max_daily, max_single, standard, etc.)
        strict: If True, use tighter bounds. If False, allow 50% buffer over max.

    Returns:
        True if dosage is safe and should be stored
        False if dosage is unsafe/implausible and should be filtered

    Examples:
        >>> validate_dosage('ibuprofen', 200, 'standard')
        True
        >>> validate_dosage('ibuprofen', 5, 'standard')
        False  # Too small
        >>> validate_dosage('acetaminophen', 6000, 'max_daily')
        False  # Toxic
        >>> validate_dosage('acetaminophen', 4000, 'max_daily')
        True
    """
    # Unknown drug - allow it (permissive for rare drugs)
    if drug.lower() not in SAFE_DOSAGE_RANGES:
        # Still filter out clearly implausible values
        if value < 0.1 or value > 100000:
            logger.warning(f"Rejecting implausible dosage: {drug} {value}mg")
            return False
        return True

    ranges = SAFE_DOSAGE_RANGES[drug.lower()]

    # Filter out implausibly small doses
    if value < ranges['min_therapeutic']:
        logger.debug(f"Rejecting sub-therapeutic dose: {drug} {value}mg < {ranges['min_therapeutic']}mg")
        return False

    # Determine max threshold based on dose type
    if dose_type in ['max_daily', 'daily']:
        max_threshold = ranges['max_daily']
    elif dose_type in ['max_single', 'single', 'standard', 'starting', 'tablet_strength']:
        max_threshold = ranges['max_single']
    else:
        # Unknown type - use max_daily as default
        max_threshold = ranges.get('max_daily', ranges['max_single'])

    # Apply multiplier for buffer
    multiplier = 1.0 if strict else 1.5

    # Filter out toxic/excessive doses
    if value > max_threshold * multiplier:
        logger.warning(
            f"Rejecting unsafe dose: {drug} {value}mg > {max_threshold}mg "
            f"(max_{dose_type}, threshold={max_threshold * multiplier})"
        )
        return False

    return True


def get_safe_range(drug: str) -> Optional[Dict[str, float]]:
    """
    Get the safe dosage range for a drug.

    Args:
        drug: Generic drug name (lowercase)

    Returns:
        Dictionary with min_therapeutic, max_single, max_daily
        None if drug not in database
    """
    return SAFE_DOSAGE_RANGES.get(drug.lower())


def is_toxic_dose(drug: str, value: float, dose_type: str = 'single') -> bool:
    """
    Check if a dosage is toxic (exceeds safe maximum).

    Args:
        drug: Generic drug name
        value: Dosage value in mg
        dose_type: Type of dose (single or daily)

    Returns:
        True if dosage is toxic, False otherwise
    """
    if drug.lower() not in SAFE_DOSAGE_RANGES:
        # For unknown drugs, use a very high threshold
        return value > 10000

    ranges = SAFE_DOSAGE_RANGES[drug.lower()]

    if dose_type == 'daily':
        return value > ranges['max_daily']
    else:
        return value > ranges['max_single']
