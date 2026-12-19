
def get_menu():
    menu = [
        # Meals
        {
            "name": "Jollof Rice",
            "category": "meal",
            "price": 500,
            "available": True,
            "unit": "portion"
        },
        {
            "name": "Fried Rice",
            "category": "meal",
            "price": 300,
            "available": True,
            "unit": "portion"
        },
        {
            "name": "White Rice",
            "category": "meal",
            "price": 300,
            "available": True,
            "unit": "portion"
        },

        # Proteins
        {
            "name": "Meat",
            "category": "protein",
            "price": 250,  # Replace with actual price
            "available": True,
            "unit": "piece"
        },
        {
            "name": "Ponmo",
            "category": "protein",
            "price": 100,  # Replace with actual price
            "available": True,
            "unit": "piece"
        },
        {
            "name": "Fish",
            "category": "protein",
            "price": 250,  # Replace with actual price
            "available": True,
            "unit": "piece"
        },

        # Packaging
        {
            "name": "TakeAway",
            "category": "packaging",
            "price": 200,
            "available": True,
            "unit": "piece"
        }
    ]

    return menu
