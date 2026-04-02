#!/usr/bin/env python3
"""
FARMTOHOME Agricultural Supply Chain Platform
Ensures transparency, fair trade for farmers, and trust for consumers
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, Response, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from flask_mail import Mail, Message
from wtforms import StringField, PasswordField, SelectField, TextAreaField, DecimalField, DateField, FileField, SubmitField
from wtforms.validators import InputRequired, Length, ValidationError, Email, NumberRange
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import json
from web3 import Web3
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from geopy.geocoders import Nominatim
import requests
import uuid
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import qrcode
from io import BytesIO
import base64

app = Flask(__name__)
app.config['SECRET_KEY'] = 'farmtohome_secret_key_2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///agri_supply_chain.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['WTF_CSRF_ENABLED'] = False  # Temporarily disable CSRF for testing

# Server configuration for URL generation
# Server configuration for URL generation (commented out to allow flexible access)
# app.config['SERVER_NAME'] = '172.16.7.105:5000'
app.config['APPLICATION_ROOT'] = '/'
app.config['PREFERRED_URL_SCHEME'] = 'http'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Email configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'your-email@gmail.com'  # Replace with your email
app.config['MAIL_PASSWORD'] = 'your-app-password'     # Replace with your app password
app.config['MAIL_DEFAULT_SENDER'] = 'your-email@gmail.com'  # Replace with your email

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please login to access this page'
mail = Mail(app)

# Blockchain setup
ganache_url = "http://127.0.0.1:7545"
w3 = Web3(Web3.HTTPProvider(ganache_url))

# Create upload directory
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def generate_payment_qr_code(match_id, amount, farmer_name, crop_name, consumer_wallet, farmer_upi_id=None):
    """Generate UPI-compatible QR code for payment"""
    try:
        # Use farmer's UPI ID if available, otherwise use default
        upi_id = farmer_upi_id if farmer_upi_id else "sriparna626@ybl"  # Default UPI ID
        
        payee_name = farmer_name.replace(" ", "_")  # Replace spaces with underscores for UPI
        transaction_note = f"FARMTOHOME_{match_id}_{crop_name}"
        
        # Create UPI payment URL
        # Format: upi://pay?pa=upi_id&pn=payee_name&am=amount&cu=INR&tn=transaction_note
        upi_url = f"upi://pay?pa={upi_id}&pn={payee_name}&am={amount}&cu=INR&tn={transaction_note}"
        
        # Create QR code with UPI URL
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        
        # Add UPI URL to QR code
        qr.add_data(upi_url)
        qr.make(fit=True)
        
        # Create QR code image with UPI branding
        qr_img = qr.make_image(fill_color="black", back_color="white")
        
        # Add UPI logo/text overlay (optional - for better recognition)
        from PIL import Image, ImageDraw, ImageFont
        
        # Convert to RGB mode for text overlay
        qr_img = qr_img.convert('RGB')
        draw = ImageDraw.Draw(qr_img)
        
        # Add "UPI" text at the bottom
        try:
            font = ImageFont.truetype("arial.ttf", 12)
        except:
            font = ImageFont.load_default()
        
        # Calculate text position (centered at bottom)
        text = "UPI PAY"
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        img_width, img_height = qr_img.size
        x = (img_width - text_width) // 2
        y = img_height - text_height - 5
        
        # Add white background for text
        draw.rectangle([x-2, y-2, x+text_width+2, y+text_height+2], fill="white")
        draw.text((x, y), text, fill="black", font=font)
        
        # Convert to base64 for web display
        buffer = BytesIO()
        qr_img.save(buffer, format='PNG')
        qr_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{qr_base64}", upi_url, upi_id
        
    except Exception as e:
        print(f"UPI QR Code generation error: {e}")
        return None, None, None

# Helper functions
def get_user_locations(user):
    """Get all locations for a user (primary + additional)"""
    locations = []
    if user.location:
        locations.append(user.location)
    
    if user.additional_locations:
        try:
            additional = json.loads(user.additional_locations)
            if isinstance(additional, list):
                locations.extend(additional)
        except:
            pass
    
    return list(set(locations))  # Remove duplicates

def get_consumer_preferred_locations(consumer_request):
    """Get all preferred locations for a consumer request"""
    locations = []
    if consumer_request.preferred_location:
        locations.append(consumer_request.preferred_location)
    
    if consumer_request.additional_preferred_locations:
        try:
            additional = json.loads(consumer_request.additional_preferred_locations)
            if isinstance(additional, list):
                locations.extend(additional)
        except:
            pass
    
    return list(set(locations))  # Remove duplicates

def generate_login_id(user_type, name):
    """Generate a unique system login ID based on user type and name"""
    import random
    import string
    
    # Get initials from name (first 2 characters)
    name_initials = ''.join([c for c in name.split() if c])[:2].upper()
    
    # User type prefix
    prefix = 'FR' if user_type == 'farmer' else 'CN'
    
    # Generate random 4-digit number
    random_digits = ''.join(random.choices(string.digits, k=4))
    
    # Create login ID: PREFIX + INITIALS + RANDOM
    login_id = f"{prefix}{name_initials}{random_digits}"
    
    # Ensure uniqueness
    counter = 1
    original_login_id = login_id
    while User.query.filter_by(login_id=login_id).first():
        login_id = f"{original_login_id}{counter}"
        counter += 1
    
    return login_id

# Email functions
def send_registration_email(user):
    """Send welcome email to newly registered user"""
    try:
        subject = "Welcome to FARMTOHOME - Thank You for Joining Us!"
        
        # Build conditional content based on user type
        if user.user_type == 'farmer':
            what_next_content = """
                    <p style="color: #666; line-height: 1.6;">
                        As a farmer, you can now:
                    </p>
                    <ul style="color: #666; line-height: 1.8;">
                        <li>List your crops for sale</li>
                        <li>Set competitive prices in INR</li>
                        <li>Connect directly with consumers</li>
                        <li>Track your sales and matches</li>
                    </ul>
                    """
        else:
            what_next_content = """
                    <p style="color: #666; line-height: 1.6;">
                        As a consumer, you can now:
                    </p>
                    <ul style="color: #666; line-height: 1.8;">
                        <li>Browse available crops</li>
                        <li>Submit purchase requests</li>
                        <li>Get AI-powered matches</li>
                        <li>Track your orders</li>
                    </ul>
                    """
        
        # Build farm details
        farm_details = ""
        if user.farm_name:
            farm_details += f'<li><strong>Farm Name:</strong> {user.farm_name}</li>'
        if user.farm_size:
            farm_details += f'<li><strong>Farm Size:</strong> {user.farm_size} acres</li>'
        
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f4f4f4;">
            <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 0 10px rgba(0,0,0,0.1);">
                <div style="text-align: center; margin-bottom: 30px;">
                    <h1 style="color: #28a745; margin-bottom: 10px;">Welcome to FARMTOHOME</h1>
                    <p style="color: #666; font-size: 16px;">Connecting Farmers and Consumers Directly</p>
                </div>
                
                <div style="margin-bottom: 30px;">
                    <h2 style="color: #333;">Dear {user.name},</h2>
                    <p style="color: #666; line-height: 1.6;">
                        Thank you for joining FARMTOHOME! We're excited to have you as part of our community 
                        dedicated to creating transparent and fair agricultural trade.
                    </p>
                </div>
                
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 8px; margin-bottom: 30px;">
                    <h3 style="color: #28a745; margin-top: 0;">Your Account Details:</h3>
                    <ul style="color: #666; line-height: 1.8;">
                        <li><strong>Account Type:</strong> {user.user_type.title()}</li>
                        <li><strong>Your System Login ID:</strong> <span style="background-color: #007bff; color: white; padding: 2px 8px; border-radius: 4px; font-family: monospace;">{user.login_id}</span></li>
                        <li><strong>Email:</strong> {user.email}</li>
                        <li><strong>Location:</strong> {user.location}</li>
                        {farm_details}
                    </ul>
                    <div style="background-color: #fff3cd; border: 1px solid #ffeaa7; padding: 10px; border-radius: 4px; margin-top: 15px;">
                        <small style="color: #856404;">
                            <strong>Important:</strong> Please save your Login ID ({user.login_id}) for future access to your account.
                        </small>
                    </div>
                </div>
                
                <div style="margin-bottom: 30px;">
                    <h3 style="color: #333;">What's Next?</h3>
                    {what_next_content}
                </div>
                
                <div style="text-align: center; margin-bottom: 30px;">
                    <a href="http://127.0.0.1:5000/login" style="background-color: #28a745; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">
                        Login to Your Dashboard
                    </a>
                </div>
                
                <div style="border-top: 1px solid #eee; padding-top: 20px; text-align: center;">
                    <p style="color: #999; font-size: 14px; margin-bottom: 0;">
                        If you have any questions, please contact our support team at sriparna626@gmail.com or call 8951286218
                    </p>
                    <p style="color: #999; font-size: 12px; margin-top: 10px;">
                        © 2024 FARMTOHOME. All rights reserved.
                    </p>
                </div>
            </div>
        </body>
        </html>
        """
        
        msg = Message(
            subject=subject,
            recipients=[user.email],
            html=html_body,
            sender=app.config['MAIL_DEFAULT_SENDER']
        )
        
        mail.send(msg)
        print(f"Registration email sent to {user.email}")
        return True
        
    except Exception as e:
        print(f"Failed to send registration email to {user.email}: {str(e)}")
        return False

# Database Models
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    login_id = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    user_type = db.Column(db.String(20), nullable=False)  # 'farmer' or 'consumer'
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    location = db.Column(db.String(200))  # Primary location (backward compatibility)
    additional_locations = db.Column(db.Text)  # JSON string for multiple locations
    upi_id = db.Column(db.String(50))  # UPI ID for payments (e.g., user@ybl)
    wallet_address = db.Column(db.String(42))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Farmer specific fields
    farm_name = db.Column(db.String(100))
    farm_size = db.Column(db.Float)
    farming_experience = db.Column(db.Integer)
    
    # Relationships
    crops = db.relationship('Crop', backref='farmer', lazy=True)
    consumer_requests = db.relationship('ConsumerRequest', backref='consumer', lazy=True)
    matches = db.relationship('Match', backref='consumer', lazy=True)

class Crop(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    crop_name = db.Column(db.String(100), nullable=False)
    crop_quantity = db.Column(db.Float, nullable=False)  # in kg
    available_quantity = db.Column(db.Float, nullable=False)
    price_per_kg = db.Column(db.Float, nullable=False)
    harvest_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text)
    photo_path = db.Column(db.String(200))
    photo_latitude = db.Column(db.Float)  # GPS latitude when photo was taken
    photo_longitude = db.Column(db.Float)  # GPS longitude when photo was taken
    photo_accuracy = db.Column(db.Float)  # GPS accuracy in meters
    photo_timestamp = db.Column(db.DateTime)  # When location was captured
    farm_location = db.Column(db.String(200), nullable=False)
    quality_grade = db.Column(db.String(20))
    certification = db.Column(db.String(100))
    blockchain_tx_hash = db.Column(db.String(66))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_available = db.Column(db.Boolean, default=True)
    
    # Relationships
    matches = db.relationship('Match', backref='crop', lazy=True)

class ConsumerRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    consumer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    crop_name = db.Column(db.String(100), nullable=False)
    required_quantity = db.Column(db.Float, nullable=False)
    max_price_per_kg = db.Column(db.Float, nullable=False)
    preferred_location = db.Column(db.String(200))  # Primary preferred location (backward compatibility)
    additional_preferred_locations = db.Column(db.Text)  # JSON string for multiple preferred locations
    delivery_date = db.Column(db.Date)
    description = db.Column(db.Text)
    quality_requirements = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    matches = db.relationship('Match', backref='consumer_request', lazy=True)

class Match(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    consumer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    crop_id = db.Column(db.Integer, db.ForeignKey('crop.id'), nullable=False)
    consumer_request_id = db.Column(db.Integer, db.ForeignKey('consumer_request.id'), nullable=False)
    match_score = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, accepted, rejected
    ai_recommendation = db.Column(db.Text)
    blockchain_tx_hash = db.Column(db.String(66))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

# Forms
class LoginForm(FlaskForm):
    login_id = StringField('Login ID', validators=[InputRequired(), Length(min=4, max=50)])
    password = PasswordField('Password', validators=[InputRequired(), Length(min=6, max=80)])
    submit = SubmitField('Login')

class RegistrationForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email(), Length(max=120)])
    password = PasswordField('Password', validators=[InputRequired(), Length(min=6, max=80)])
    name = StringField('Full Name', validators=[InputRequired(), Length(min=2, max=100)])
    phone = StringField('Phone Number', validators=[Length(max=20)])
    location = StringField('Primary Location', validators=[InputRequired(), Length(max=200)])
    additional_locations = TextAreaField('Additional Locations (Optional)', 
                                     description='Enter additional locations, one per line',
                                     validators=[Length(max=1000)])
    upi_id = StringField('UPI ID (Optional)', 
                        description='For farmers to receive payments (e.g., yourname@ybl)',
                        validators=[Length(max=50)])
    user_type = SelectField('User Type', choices=[('farmer', 'Farmer'), ('consumer', 'Consumer')], validators=[InputRequired()])
    
    # Farmer specific fields
    farm_name = StringField('Farm Name', validators=[Length(max=100)])
    farm_size = StringField('Farm Size (acres)', validators=[Length(max=20)])
    farming_experience = StringField('Farming Experience (years)', validators=[Length(max=20)])
    
    submit = SubmitField('Register')

class CropForm(FlaskForm):
    crop_name = StringField('Crop Name', validators=[InputRequired(), Length(min=2, max=100)])
    crop_quantity = DecimalField('Total Quantity (kg)', validators=[InputRequired(), NumberRange(min=0.1)])
    available_quantity = DecimalField('Available Quantity (kg)', validators=[InputRequired(), NumberRange(min=0.1)])
    price_per_kg = DecimalField('Price per kg (₹)', validators=[InputRequired(), NumberRange(min=0.01)])
    harvest_date = DateField('Harvest Date', validators=[InputRequired()])
    farm_location = StringField('Farm Location', validators=[InputRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[Length(max=500)])
    quality_grade = SelectField('Quality Grade', choices=[
        ('A', 'Grade A - Premium'),
        ('B', 'Grade B - Standard'),
        ('C', 'Grade C - Economy')
    ])
    certification = StringField('Certification', validators=[Length(max=100)])
    photo = FileField('Crop Photo')
    submit = SubmitField('Add Crop')

class ConsumerRequestForm(FlaskForm):
    crop_name = StringField('Crop Name', validators=[InputRequired(), Length(min=2, max=100)])
    required_quantity = DecimalField('Required Quantity (kg)', validators=[InputRequired(), NumberRange(min=0.1)])
    max_price_per_kg = DecimalField('Maximum Price per kg (₹)', validators=[InputRequired(), NumberRange(min=0.01)])
    preferred_location = StringField('Primary Preferred Location', validators=[Length(max=200)])
    additional_preferred_locations = TextAreaField('Additional Preferred Locations (Optional)', 
                                                  description='Enter additional preferred locations, one per line',
                                                  validators=[Length(max=1000)])
    delivery_date = DateField('Preferred Delivery Date')
    description = TextAreaField('Description', validators=[Length(max=500)])
    quality_requirements = TextAreaField('Quality Requirements', validators=[Length(max=500)])
    submit = SubmitField('Submit Request')

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# AI Matching Algorithm
class AIMatcher:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(stop_words='english')
        self.geolocator = Nominatim(user_agent="agri_supply_chain")
    
    def calculate_match_score(self, crop, consumer_request):
        score = 0.0
        reasons = []
        
        # Price matching (30% weight) - Enhanced with price proximity
        price_ratio = crop.price_per_kg / consumer_request.max_price_per_kg
        
        if price_ratio <= 0.95:  # Farmer price is 5% or more below consumer max
            price_score = 1.0
            reasons.append(f"Excellent price: ₹{crop.price_per_kg}/kg ({(1-price_ratio)*100:.0f}% below max)")
        elif price_ratio <= 1.05:  # Farmer price is within 5% of consumer max
            price_score = 0.8 + (1.05 - price_ratio) * 4  # Gradual score from 0.8 to 1.0
            if price_ratio <= 1.0:
                reasons.append(f"Good price: ₹{crop.price_per_kg}/kg (within budget)")
            else:
                reasons.append(f"Reasonable price: ₹{crop.price_per_kg}/kg (slightly above budget)")
        elif price_ratio <= 1.20:  # Up to 20% above max
            price_score = 0.5 - (price_ratio - 1.05) * 2  # Gradual score reduction
            reasons.append(f"Higher price: ₹{crop.price_per_kg}/kg ({(price_ratio-1)*100:.0f}% above max)")
        else:  # More than 20% above max
            price_score = max(0.1, 0.3 - (price_ratio - 1.20) * 0.5)  # Minimal score for very high prices
            reasons.append(f"High price: ₹{crop.price_per_kg}/kg ({(price_ratio-1)*100:.0f}% above max)")
        
        if crop.available_quantity >= consumer_request.required_quantity:
            quantity_score = 1.0
            reasons.append(f"Sufficient quantity: {crop.available_quantity}kg available")
        else:
            quantity_score = crop.available_quantity / consumer_request.required_quantity
            reasons.append(f"Limited quantity: {crop.available_quantity}kg available, need {consumer_request.required_quantity}kg")
        
        # Location matching (20% weight)
        location_score = self._calculate_location_similarity(crop, consumer_request)
        if location_score > 0.7:
            reasons.append(f"Good location match")
        else:
            reasons.append(f"Location considerations")
        
        # Crop name matching (15% weight)
        name_similarity = self._calculate_text_similarity(crop.crop_name, consumer_request.crop_name)
        if name_similarity > 0.8:
            reasons.append(f"Perfect crop match: {crop.crop_name}")
        else:
            reasons.append(f"Crop: {crop.crop_name}")
        
        # Quality matching (10% weight)
        quality_score = self._calculate_quality_match(crop.quality_grade, consumer_request.quality_requirements)
        
        # Freshness (harvest date) (bonus)
        freshness_score = self._calculate_freshness_score(crop.harvest_date)
        
        # Calculate weighted score
        final_score = (
            price_score * 0.30 +
            quantity_score * 0.25 +
            location_score * 0.20 +
            name_similarity * 0.15 +
            quality_score * 0.10
        ) + freshness_score
        
        return min(1.0, final_score), reasons
    
    def _calculate_location_similarity(self, crop, consumer_request):
        """Calculate location similarity with multiple locations support"""
        # Get all farmer locations (crop location + farmer's additional locations)
        farmer_locations = []
        if crop.farm_location:
            farmer_locations.append(crop.farm_location)
        
        # Get farmer's additional locations
        farmer_user_locations = get_user_locations(crop.farmer)
        farmer_locations.extend(farmer_user_locations)
        
        # Get all consumer preferred locations
        consumer_locations = get_consumer_preferred_locations(consumer_request)
        
        # Remove duplicates
        farmer_locations = list(set(farmer_locations))
        consumer_locations = list(set(consumer_locations))
        
        # If no locations, return neutral score
        if not farmer_locations or not consumer_locations:
            return 0.5
        
        # Calculate similarity for all location combinations
        max_similarity = 0.0
        best_match = None
        
        for farmer_loc in farmer_locations:
            for consumer_loc in consumer_locations:
                similarity = self._calculate_single_location_similarity(farmer_loc, consumer_loc)
                if similarity > max_similarity:
                    max_similarity = similarity
                    best_match = (farmer_loc, consumer_loc)
        
        return max_similarity
    
    def _calculate_single_location_similarity(self, location1, location2):
        """Calculate similarity between two single locations"""
        if not location1 or not location2:
            return 0.5
        
        try:
            loc1 = self.geolocator.geocode(location1)
            loc2 = self.geolocator.geocode(location2)
            
            if loc1 and loc2:
                distance = ((loc1.latitude - loc2.latitude)**2 + (loc1.longitude - loc2.longitude)**2)**0.5
                similarity = max(0, 1 - distance * 100)  # Rough distance calculation
                return similarity
        except:
            pass
        
        # Fallback to text similarity
        return self._calculate_text_similarity(location1, location2)
    
    def _calculate_text_similarity(self, text1, text2):
        if not text1 or not text2:
            return 0.5
        
        try:
            texts = [text1, text2]
            tfidf_matrix = self.vectorizer.fit_transform(texts)
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return similarity
        except:
            return 0.5
    
    def _calculate_quality_match(self, quality_grade, requirements):
        if not requirements:
            return 0.8
        
        grade_scores = {'A': 1.0, 'B': 0.7, 'C': 0.4}
        base_score = grade_scores.get(quality_grade, 0.5)
        
        # Check if requirements mention specific quality
        if 'premium' in requirements.lower() or 'grade a' in requirements.lower():
            return base_score if quality_grade == 'A' else 0.3
        elif 'standard' in requirements.lower() or 'grade b' in requirements.lower():
            return base_score if quality_grade in ['A', 'B'] else 0.2
        
        return base_score
    
    def _calculate_freshness_score(self, harvest_date):
        if not harvest_date:
            return 0.0
        
        days_since_harvest = (datetime.now().date() - harvest_date).days
        
        if days_since_harvest <= 7:
            return 0.1  # 10% bonus for very fresh
        elif days_since_harvest <= 30:
            return 0.05  # 5% bonus for fresh
        else:
            return 0.0

# Blockchain Integration
class BlockchainManager:
    def __init__(self):
        if w3.is_connected():
            self.connected = True
            self.default_account = w3.eth.accounts[0] if w3.eth.accounts else None
        else:
            self.connected = False
            self.default_account = None
    
    def record_crop_on_blockchain(self, crop_id, farmer_address, crop_data):
        if not self.connected:
            return None
        
        try:
            # Create transaction data
            tx_data = {
                'from': self.default_account,
                'to': farmer_address,
                'value': 0,
                'gas': 200000,
                'gasPrice': w3.eth.gas_price,
                'data': self._encode_crop_data(crop_id, crop_data)
            }
            
            # Send transaction
            tx_hash = w3.eth.send_transaction(tx_data)
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
            
            return receipt['transactionHash'].hex()
        except Exception as e:
            print(f"Blockchain error: {e}")
            return None
    
    def _encode_crop_data(self, crop_id, crop_data):
        # Simplified encoding - in production, use proper smart contract
        data_str = f"CROP_{crop_id}_{json.dumps(crop_data)}"
        return data_str.encode('utf-8').hex()

# Initialize AI matcher and blockchain manager
ai_matcher = AIMatcher()
blockchain_manager = BlockchainManager()

# Routes
@app.route('/favicon.ico')
def favicon():
    """Serve a simple favicon to prevent 404 errors"""
    # Create a minimal 1x1 pixel transparent GIF as favicon
    favicon_data = b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02\x04\x01\x00\x3b'
    return Response(favicon_data, mimetype='image/x-icon')

@app.route('/')
def home():
    # Calculate real-time statistics
    total_farmers = User.query.filter_by(user_type='farmer').count()
    total_consumers = User.query.filter_by(user_type='consumer').count()
    total_crops = Crop.query.count()
    total_requests = ConsumerRequest.query.count()
    total_matches = Match.query.count()
    completed_matches = Match.query.filter_by(status='accepted').count()
    
    # Calculate success rate
    success_rate = (completed_matches / total_matches * 100) if total_matches > 0 else 0
    
    # Calculate total value of available crops
    total_value = db.session.query(db.func.sum(Crop.price_per_kg * Crop.available_quantity)).filter(Crop.is_available == True).scalar() or 0
    
    stats = {
        'total_farmers': total_farmers,
        'total_consumers': total_consumers,
        'total_crops': total_crops,
        'total_requests': total_requests,
        'total_matches': total_matches,
        'completed_matches': completed_matches,
        'success_rate': round(success_rate, 1),
        'total_value': round(total_value, 2)
    }
    
    return render_template('home.html', stats=stats)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(login_id=form.login_id.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash('Login successful!', 'success')
            if user.user_type == 'farmer':
                return redirect(url_for('farmer_dashboard'))
            else:
                return redirect(url_for('consumer_dashboard'))
        else:
            flash('Invalid login ID or password', 'error')
    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    print(f"Request method: {request.method}")
    if request.method == 'POST':
        print(f"Form submitted: {form.validate_on_submit()}")
        print(f"Form errors: {form.errors}")
        print(f"User type: {form.user_type.data}")
    
    if form.validate_on_submit():
        print("Form validation passed!")
        # For consumers, set empty values for farm fields to avoid validation errors
        if form.user_type.data == 'consumer':
            farm_size_value = 0.0
            print("Consumer registration detected")
        elif form.user_type.data == 'farmer':
            # Validate farm_size for farmers
            try:
                farm_size_value = float(form.farm_size.data) if form.farm_size.data else 0.0
                if farm_size_value < 0:
                    flash('Farm size must be a valid number greater than or equal to 0', 'error')
                    return render_template('register.html', form=form)
            except ValueError:
                flash('Farm size must be a valid number', 'error')
                return render_template('register.html', form=form)
            print("Farmer registration detected")
        else:
            farm_size_value = 0.0
        
        # Check if email already exists
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered', 'error')
            return render_template('register.html', form=form)
        
        # Generate system login ID
        generated_login_id = generate_login_id(form.user_type.data, form.name.data)
        print(f"Generated login ID: {generated_login_id}")
        
        # Process additional locations
        additional_locations = []
        if form.additional_locations.data:
            # Split by lines and clean up
            locations = [loc.strip() for loc in form.additional_locations.data.split('\n') if loc.strip()]
            additional_locations = locations
        
        # Create new user
        user = User(
            login_id=generated_login_id,
            email=form.email.data,
            password=generate_password_hash(form.password.data),
            name=form.name.data,
            phone=form.phone.data,
            location=form.location.data,
            additional_locations=json.dumps(additional_locations) if additional_locations else None,
            upi_id=form.upi_id.data if form.upi_id.data else None,
            user_type=form.user_type.data,
            farm_name=form.farm_name.data if form.user_type.data == 'farmer' else None,
            farm_size=farm_size_value if form.user_type.data == 'farmer' else None,
            farming_experience=form.farming_experience.data if form.user_type.data == 'farmer' else None
        )
        
        # Generate wallet address
        if blockchain_manager.connected:
            account = w3.eth.account.create()
            user.wallet_address = account.address
        
        db.session.add(user)
        db.session.commit()
        
        # Send welcome email
        send_registration_email(user)
        
        # Redirect to success page with user details
        return redirect(url_for('registration_success', user_id=user.id))
    
    return render_template('register.html', form=form)

@app.route('/registration_success/<int:user_id>')
def registration_success(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return abort(404)
    return render_template('registration_success.html', user=user)

@app.route('/farmer_dashboard')
@login_required
def farmer_dashboard():
    if current_user.user_type != 'farmer':
        flash('Access denied. Farmer account required.', 'error')
        return redirect(url_for('home'))
    
    crops = Crop.query.filter_by(farmer_id=current_user.id).all()
    return render_template('farmer_dashboard.html', crops=crops)

@app.route('/consumer_dashboard')
@login_required
def consumer_dashboard():
    if current_user.user_type != 'consumer':
        flash('Access denied. Consumer account required.', 'error')
        return redirect(url_for('home'))
    
    requests = ConsumerRequest.query.filter_by(consumer_id=current_user.id).all()
    matches = Match.query.filter_by(consumer_id=current_user.id).all()
    
    return render_template('consumer_dashboard.html', requests=requests, matches=matches)

@app.route('/add_crop', methods=['GET', 'POST'])
@login_required
def add_crop():
    if current_user.user_type != 'farmer':
        flash('Access denied. Farmer account required.', 'error')
        return redirect(url_for('home'))
    
    form = CropForm()
    if form.validate_on_submit():
        # Handle photo capture (from camera or file upload)
        photo_path = None
        photo_data = request.form.get('photo_data')
        
        if photo_data and photo_data.startswith('data:image'):
            # Handle base64 photo data from camera capture
            import base64
            from io import BytesIO
            
            # Extract the base64 part of the data URL
            header, encoded = photo_data.split(',', 1)
            decoded_data = base64.b64decode(encoded)
            
            # Generate unique filename
            unique_filename = f"camera_capture_{uuid.uuid4()}.jpg"
            photo_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            
            # Save the image
            with open(photo_path, 'wb') as f:
                f.write(decoded_data)
            
            photo_path = f"uploads/{unique_filename}"
            
        elif form.photo.data:
            # Handle traditional file upload
            filename = secure_filename(form.photo.data.filename)
            unique_filename = f"{uuid.uuid4()}_{filename}"
            photo_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            form.photo.data.save(photo_path)
            photo_path = f"uploads/{unique_filename}"
        
        # Create crop record
        crop = Crop(
            farmer_id=current_user.id,
            crop_name=form.crop_name.data,
            crop_quantity=float(form.crop_quantity.data),
            available_quantity=float(form.available_quantity.data),
            price_per_kg=float(form.price_per_kg.data),
            harvest_date=form.harvest_date.data,
            farm_location=form.farm_location.data,
            description=form.description.data,
            quality_grade=form.quality_grade.data,
            certification=form.certification.data,
            photo_path=photo_path,
            photo_latitude=float(request.form.get('photo_latitude', 0)) if request.form.get('photo_latitude') else None,
            photo_longitude=float(request.form.get('photo_longitude', 0)) if request.form.get('photo_longitude') else None,
            photo_accuracy=float(request.form.get('location_accuracy', 0)) if request.form.get('location_accuracy') else None,
            photo_timestamp=datetime.fromtimestamp(int(request.form.get('location_timestamp', 0))/1000) if request.form.get('location_timestamp') else None
        )
        
        db.session.add(crop)
        db.session.commit()
        
        # Record on blockchain
        crop_data = {
            'crop_name': crop.crop_name,
            'quantity': crop.crop_quantity,
            'price': crop.price_per_kg,
            'farmer': current_user.name,
            'location': crop.farm_location
        }
        tx_hash = blockchain_manager.record_crop_on_blockchain(crop.id, current_user.wallet_address, crop_data)
        
        if tx_hash:
            crop.blockchain_tx_hash = tx_hash
            db.session.commit()
        
        flash('Crop added successfully!', 'success')
        return redirect(url_for('farmer_dashboard'))
    
    return render_template('add_crop.html', form=form)

@app.route('/add_consumer_request', methods=['GET', 'POST'])
@login_required
def add_consumer_request():
    if current_user.user_type != 'consumer':
        flash('Access denied. Consumer account required.', 'error')
        return redirect(url_for('home'))
    
    form = ConsumerRequestForm()
    if form.validate_on_submit():
        # Process additional preferred locations
        additional_preferred_locations = []
        if form.additional_preferred_locations.data:
            # Split by lines and clean up
            locations = [loc.strip() for loc in form.additional_preferred_locations.data.split('\n') if loc.strip()]
            additional_preferred_locations = locations
        
        request = ConsumerRequest(
            consumer_id=current_user.id,
            crop_name=form.crop_name.data,
            required_quantity=float(form.required_quantity.data),
            max_price_per_kg=float(form.max_price_per_kg.data),
            preferred_location=form.preferred_location.data,
            additional_preferred_locations=json.dumps(additional_preferred_locations) if additional_preferred_locations else None,
            delivery_date=form.delivery_date.data,
            description=form.description.data,
            quality_requirements=form.quality_requirements.data
        )
        
        db.session.add(request)
        db.session.commit()
        
        # Trigger AI matching
        _find_matches_for_request(request.id)
        
        flash('Request submitted successfully! AI is finding matches...', 'success')
        return redirect(url_for('consumer_dashboard'))
    
    return render_template('add_consumer_request.html', form=form)

def _find_matches_for_request(request_id):
    consumer_request = db.session.get(ConsumerRequest, request_id)
    if not consumer_request:
        return
    
    # Find available crops
    available_crops = Crop.query.filter_by(is_available=True).all()
    
    for crop in available_crops:
        score, reasons = ai_matcher.calculate_match_score(crop, consumer_request)
        
        # Only create matches with good scores
        if score > 0.5:
            match = Match(
                consumer_id=consumer_request.consumer_id,
                crop_id=crop.id,
                consumer_request_id=request_id,
                match_score=score,
                ai_recommendation=" | ".join(reasons)
            )
            
            db.session.add(match)
    
    db.session.commit()

@app.route('/view_matches')
@login_required
def view_matches():
    if current_user.user_type != 'consumer':
        flash('Access denied. Consumer account required.', 'error')
        return redirect(url_for('home'))
    
    matches = Match.query.filter_by(consumer_id=current_user.id, status='pending').all()
    return render_template('view_matches.html', matches=matches)

@app.route('/accept_match/<int:match_id>')
@login_required
def accept_match(match_id):
    match = Match.query.get_or_404(match_id)
    
    if match.consumer_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('consumer_dashboard'))
    
    match.status = 'accepted'
    match.updated_at = datetime.utcnow()
    
    # Update crop available quantity
    crop = match.crop
    consumer_request = match.consumer_request
    
    if crop.available_quantity >= consumer_request.required_quantity:
        crop.available_quantity -= consumer_request.required_quantity
        if crop.available_quantity == 0:
            crop.is_available = False
    
    # Record transaction on blockchain
    transaction_data = {
        'match_id': match.id,
        'crop_id': crop.id,
        'consumer_id': current_user.id,
        'farmer_id': crop.farmer_id,
        'quantity': consumer_request.required_quantity,
        'price': crop.price_per_kg,
        'total_amount': consumer_request.required_quantity * crop.price_per_kg
    }
    
    tx_hash = blockchain_manager.record_crop_on_blockchain(match.id, current_user.wallet_address, transaction_data)
    if tx_hash:
        match.blockchain_tx_hash = tx_hash
    
    db.session.commit()
    
    # Generate QR code for payment
    total_amount = consumer_request.required_quantity * crop.price_per_kg
    qr_code, upi_url, upi_id = generate_payment_qr_code(
        match_id=match.id,
        amount=total_amount,
        farmer_name=crop.farmer.name,
        crop_name=crop.crop_name,
        consumer_wallet=current_user.wallet_address,
        farmer_upi_id=crop.farmer.upi_id
    )
    
    flash(f'Match accepted! Total cost: ₹{total_amount:.2f}', 'success')
    return redirect(url_for('payment_page', match_id=match.id))

@app.route('/payment/<int:match_id>')
@login_required
def payment_page(match_id):
    match = Match.query.get_or_404(match_id)
    
    if match.consumer_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('consumer_dashboard'))
    
    if match.status != 'accepted':
        flash('Invalid match status', 'error')
        return redirect(url_for('consumer_dashboard'))
    
    crop = match.crop
    consumer_request = match.consumer_request
    total_amount = consumer_request.required_quantity * crop.price_per_kg
    
    # Generate QR code for payment
    qr_code, upi_url, upi_id = generate_payment_qr_code(
        match_id=match.id,
        amount=total_amount,
        farmer_name=crop.farmer.name,
        crop_name=crop.crop_name,
        consumer_wallet=current_user.wallet_address,
        farmer_upi_id=crop.farmer.upi_id
    )
    
    return render_template('payment.html', 
                         match=match, 
                         crop=crop, 
                         consumer_request=consumer_request,
                         total_amount=total_amount,
                         qr_code=qr_code,
                         upi_url=upi_url,
                         upi_id=upi_id)

@app.route('/delete_request/<int:request_id>')
@login_required
def delete_consumer_request(request_id):
    """Delete a consumer request"""
    request = ConsumerRequest.query.get_or_404(request_id)
    
    # Check if the request belongs to the current user
    if request.consumer_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('consumer_dashboard'))
    
    # Check if there are any accepted matches for this request
    accepted_matches = Match.query.filter_by(consumer_request_id=request_id, status='accepted').count()
    if accepted_matches > 0:
        flash('Cannot delete request with accepted matches', 'error')
        return redirect(url_for('consumer_dashboard'))
    
    # Delete all pending matches for this request
    Match.query.filter_by(consumer_request_id=request_id).delete()
    
    # Delete the request
    db.session.delete(request)
    db.session.commit()
    
    flash('Request deleted successfully', 'success')
    return redirect(url_for('consumer_dashboard'))

@app.route('/delete_crop/<int:crop_id>')
@login_required
def delete_crop(crop_id):
    """Delete a crop"""
    crop = Crop.query.get_or_404(crop_id)
    
    # Check if the crop belongs to the current user
    if crop.farmer_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('farmer_dashboard'))
    
    # Check if there are any accepted matches for this crop
    accepted_matches = Match.query.filter_by(crop_id=crop_id, status='accepted').count()
    if accepted_matches > 0:
        flash('Cannot delete crop with accepted matches', 'error')
        return redirect(url_for('farmer_dashboard'))
    
    # Delete all matches for this crop
    Match.query.filter_by(crop_id=crop_id).delete()
    
    # Delete crop photo if exists
    if crop.photo_path:
        photo_file = os.path.join(app.config['UPLOAD_FOLDER'], os.path.basename(crop.photo_path))
        if os.path.exists(photo_file):
            os.remove(photo_file)
    
    # Delete the crop
    db.session.delete(crop)
    db.session.commit()
    
    flash('Crop deleted successfully', 'success')
    return redirect(url_for('farmer_dashboard'))

@app.route('/edit_crop/<int:crop_id>', methods=['GET', 'POST'])
@login_required
def edit_crop(crop_id):
    """Edit an existing crop"""
    crop = Crop.query.get_or_404(crop_id)
    
    # Check if the crop belongs to the current user
    if crop.farmer_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('farmer_dashboard'))
    
    # Check if there are accepted matches
    accepted_matches = Match.query.filter_by(crop_id=crop_id, status='accepted').count()
    if accepted_matches > 0:
        flash('Cannot edit crop with accepted matches', 'error')
        return redirect(url_for('farmer_dashboard'))
    
    form = CropForm()
    
    if form.validate_on_submit():
        # Update crop details
        crop.crop_name = form.crop_name.data
        crop.crop_quantity = float(form.crop_quantity.data)
        crop.available_quantity = float(form.available_quantity.data)
        crop.price_per_kg = float(form.price_per_kg.data)
        crop.harvest_date = form.harvest_date.data
        crop.farm_location = form.farm_location.data
        crop.description = form.description.data
        crop.quality_grade = form.quality_grade.data
        crop.certification = form.certification.data
        
        # Handle photo upload
        if form.photo.data:
            # Delete old photo if exists
            if crop.photo_path:
                old_photo = os.path.join(app.config['UPLOAD_FOLDER'], os.path.basename(crop.photo_path))
                if os.path.exists(old_photo):
                    os.remove(old_photo)
            
            # Upload new photo
            filename = secure_filename(form.photo.data.filename)
            unique_filename = f"{uuid.uuid4()}_{filename}"
            photo_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            form.photo.data.save(photo_path)
            crop.photo_path = f"uploads/{unique_filename}"
        
        # Update location data if provided
        crop.photo_latitude = float(request.form.get('photo_latitude', 0)) if request.form.get('photo_latitude') else None
        crop.photo_longitude = float(request.form.get('photo_longitude', 0)) if request.form.get('photo_longitude') else None
        crop.photo_accuracy = float(request.form.get('location_accuracy', 0)) if request.form.get('location_accuracy') else None
        crop.photo_timestamp = datetime.fromtimestamp(int(request.form.get('location_timestamp', 0))/1000) if request.form.get('location_timestamp') else None
        
        db.session.commit()
        
        flash('Crop updated successfully!', 'success')
        return redirect(url_for('farmer_dashboard'))
    
    # Pre-fill form with existing data
    form.crop_name.data = crop.crop_name
    form.crop_quantity.data = crop.crop_quantity
    form.available_quantity.data = crop.available_quantity
    form.price_per_kg.data = crop.price_per_kg
    form.harvest_date.data = crop.harvest_date
    form.farm_location.data = crop.farm_location
    form.description.data = crop.description
    form.quality_grade.data = crop.quality_grade
    form.certification.data = crop.certification
    
    return render_template('edit_crop.html', form=form, crop=crop)

@app.route('/update_upi_id', methods=['POST'])
@login_required
def update_upi_id():
    """Update user's UPI ID"""
    upi_id = request.form.get('upi_id', '').strip()
    
    if not upi_id:
        flash('UPI ID is required', 'error')
        return redirect(url_for('profile'))
    
    # Basic UPI ID validation
    if '@' not in upi_id:
        flash('Please enter a valid UPI ID (e.g., yourname@ybl)', 'error')
        return redirect(url_for('profile'))
    
    current_user.upi_id = upi_id
    db.session.commit()
    
    flash('UPI ID updated successfully!', 'success')
    return redirect(url_for('profile'))

@app.route('/profile')
@login_required
def profile():
    """User profile page"""
    return render_template('profile.html', user=current_user)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

@app.route('/api/matches/<int:request_id>')
@login_required
def api_matches(request_id):
    consumer_request = ConsumerRequest.query.get_or_404(request_id)
    
    if consumer_request.consumer_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    matches = Match.query.filter_by(consumer_request_id=request_id).all()
    match_data = []
    
    for match in matches:
        match_data.append({
            'id': match.id,
            'crop_name': match.crop.crop_name,
            'farmer_name': match.crop.farmer.name,
            'price_per_kg': match.crop.price_per_kg,
            'available_quantity': match.crop.available_quantity,
            'match_score': match.match_score,
            'ai_recommendation': match.ai_recommendation,
            'farm_location': match.crop.farm_location,
            'harvest_date': match.crop.harvest_date.isoformat(),
            'quality_grade': match.crop.quality_grade
        })
    
    return jsonify(match_data)

# Initialize database
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
