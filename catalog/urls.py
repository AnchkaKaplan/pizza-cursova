from django.urls import path
from .views import menu_list, pizzeria_list, menu_item_detail, pickup_location_list
from .resources import pizzeria_detail

urlpatterns = [
    path("", pizzeria_list, name="pizzeria-list"),
    path("<int:pizzeria_id>/", pizzeria_detail, name="pizzeria-detail"),
    path("<int:pizzeria_id>/pickup-locations/", pickup_location_list, name="pickup-location-list"),
    path("<int:pizzeria_id>/menu/", menu_list, name="menu-list"),
    path("<int:pizzeria_id>/menu/<item_id>/", menu_item_detail, name="menu-item-detail")
    
]
