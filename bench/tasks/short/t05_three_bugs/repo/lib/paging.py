def page(items, page_no, per_page):
    """Stránky se číslují od 1."""
    start = page_no * per_page
    return items[start:start + per_page]

def page_count(n_items, per_page):
    return n_items // per_page
