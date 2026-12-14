from decimal import Decimal


def format_number(value):
    text = format(value, 'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text


def exclusion_reason(material):
    if material.quality_status != 'approved':
        return 'Quality is not approved'
    if material.ownership != 'factory':
        return 'Ownership is not verified as factory-owned'
    if material.restriction != 'allowed':
        return 'Reuse permission is not verified'
    if material.category.lower() in ('label', 'hangtag') or material.buyer.strip():
        return 'Buyer-specific material requires manual review'
    return None


def estimate(materials, required, purchase_price=None):
    eligible = Decimal('0')
    for material in materials:
        if exclusion_reason(material) is None:
            eligible += material.quantity
    reuse = min(required, eligible)
    shortfall = required - reuse
    return {
        'eligible_quantity': format_number(eligible),
        'potential_reuse': format_number(reuse),
        'purchase_shortfall': format_number(shortfall),
        'potential_avoided_cost_bdt': format_number(reuse * purchase_price) if purchase_price is not None else None,
        'estimated_purchase_cost_bdt': format_number(shortfall * purchase_price) if purchase_price is not None else None,
        'note': 'Estimate only. Confirm buyer permission, current stock and manager approval before issuing materials.',
    }
