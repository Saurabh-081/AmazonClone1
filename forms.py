from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from mongo_db import find_document

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

    def validate_username(self, username):
        user = find_document('users', {'username': username.data})
        if user:
            raise ValidationError('That username is already taken. Please choose a different one.')

    def validate_email(self, email):
        user = find_document('users', {'email': email.data})
        if user:
            raise ValidationError('That email is already registered. Please use a different one.')

class CheckoutForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired(), Length(max=64)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(max=64)])
    address = StringField('Address', validators=[DataRequired(), Length(max=256)])
    city = StringField('City', validators=[DataRequired(), Length(max=64)])
    state = StringField('State', validators=[DataRequired(), Length(max=64)])
    zip_code = StringField('ZIP Code', validators=[DataRequired(), Length(max=20)])
    payment_method = SelectField('Payment Method', 
                                choices=[
                                    ('credit_card', 'Credit Card'),
                                    ('debit_card', 'Debit Card'),
                                    ('paypal', 'PayPal')
                                ],
                                validators=[DataRequired()])
    card_number = StringField('Card Number', validators=[Length(max=16)])
    card_expiry = StringField('Expiry (MM/YY)', validators=[Length(max=5)])
    card_cvv = StringField('CVV', validators=[Length(max=4)])
    save_info = BooleanField('Save this information for next time')
    submit = SubmitField('Place Order')

class ReviewForm(FlaskForm):
    rating = SelectField('Rating', 
                        choices=[
                            ('5', '5 Stars'),
                            ('4', '4 Stars'),
                            ('3', '3 Stars'),
                            ('2', '2 Stars'),
                            ('1', '1 Star')
                        ],
                        validators=[DataRequired()])
    content = TextAreaField('Review', validators=[DataRequired(), Length(min=10, max=500)])
    submit = SubmitField('Submit Review')

class SearchForm(FlaskForm):
    query = StringField('Search', validators=[DataRequired()])
    submit = SubmitField('Search')