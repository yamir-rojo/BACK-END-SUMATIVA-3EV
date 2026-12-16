from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from .models import Encargo

User = get_user_model()


class RegistroUsuarioForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=150,
        required=True,
        label='Nombre',
    )
    email = forms.EmailField(
        required=True,
        label='Correo electrónico',
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'email')
        labels = {
            'username': 'Nombre de usuario',
        }

    def clean_first_name(self):
        nombre = self.cleaned_data['first_name'].strip()
        if not nombre:
            raise forms.ValidationError('Este campo es obligatorio.')
        return nombre

    def clean_email(self):
        correo = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=correo).exists():
            raise forms.ValidationError(
                'Ya existe una cuenta registrada con este correo electrónico.',
            )
        return correo

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.first_name = self.cleaned_data['first_name']
        usuario.email = self.cleaned_data['email']
        if commit:
            usuario.save()
        return usuario


class EncargoForm(forms.ModelForm):
    cantidad = forms.IntegerField(
        min_value=1,
        max_value=3,
        label='Cantidad de unidades',
        widget=forms.NumberInput(attrs={'min': 1, 'max': 3}),
    )

    def __init__(self, *args, producto, **kwargs):
        self.producto = producto
        super().__init__(*args, **kwargs)

    class Meta:
        model = Encargo
        fields = ('nombre_cliente', 'correo_cliente', 'fecha_retiro', 'cantidad')
        labels = {
            'nombre_cliente': 'Nombre',
            'correo_cliente': 'Correo electrónico',
            'fecha_retiro': 'Fecha de retiro',
        }
        widgets = {
            'fecha_retiro': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean_fecha_retiro(self):
        fecha_retiro = self.cleaned_data['fecha_retiro']
        if fecha_retiro < timezone.localdate():
            raise forms.ValidationError(
                'La fecha de retiro no puede ser anterior a hoy.',
            )
        return fecha_retiro

    def clean_cantidad(self):
        cantidad = self.cleaned_data['cantidad']
        if cantidad > self.producto.stock:
            raise forms.ValidationError(
                f'Solo hay {self.producto.stock} unidades disponibles.',
            )
        return cantidad
