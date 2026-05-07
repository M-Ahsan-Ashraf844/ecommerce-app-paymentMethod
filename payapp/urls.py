from django.urls import path
from . import views
from .views import Cart,Cartview,Checkout


urlpatterns = [
    path('dashboard/',views.store_dashboard,name='store_dashboard'),

    path('admin-cust/',views.admin_base,name='admin_base'),

    path('',views.login_view,name='admin_login'),
    path('admin-logout/',views.logout_view,name='admin_logout'),
    path('admin-signup/',views.signup_view,name='admin_signup'),

    path('admin-dashboard/',views.dashboard,name='dashboard'),
    path('orders/',views.orders,name='orders'),
    path('categories',views.categories,name='categories'),
    path('add_product/',views.add_product,name='add_product'),
    path('product/',views.products,name='products'),
    path('edit_product/<int:product_id>/',views.edit_product,name='edit_product'),
    path('delete_product/<int:product_id>/',views.delete_product,name='delete_product'),
    path('order-history',views.order_history,name='order_history'),

    path('cart/<int:product_id>/',Cart.as_view(),name='cart'),
    path('mycart/',Cartview.as_view(),name='mycart'),
    path('remove-cart/<int:product_id>/',views.remove_from_cart,name='remove_from_cart'),
    path('checkout/',Checkout.as_view(),name='checkout'),


]