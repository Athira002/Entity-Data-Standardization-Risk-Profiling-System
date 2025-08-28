from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import csv
import io
import re
import json
from fastapi.responses import JSONResponse


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class Company(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    # Raw data
    raw_name: str
    raw_address: Optional[str] = None
    raw_country: Optional[str] = None
    raw_industry: Optional[str] = None
    registration_number: Optional[str] = None
    
    # Standardized data
    standardized_name: str
    standardized_address: Optional[str] = None
    standardized_country: Optional[str] = None
    standardized_industry: Optional[str] = None
    
    # Metadata
    data_source: str  # "csv_upload" or "api_mock"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data_quality_score: float = 0.0

class CompanyCreate(BaseModel):
    raw_name: str
    raw_address: Optional[str] = None
    raw_country: Optional[str] = None
    raw_industry: Optional[str] = None
    registration_number: Optional[str] = None
    data_source: str = "manual"

class UploadResponse(BaseModel):
    message: str
    companies_processed: int
    companies_created: int
    errors: List[str] = []

# Data standardization functions
def standardize_company_name(raw_name: str) -> str:
    """Standardize company names by removing common suffixes and cleaning"""
    if not raw_name:
        return ""
    
    # Convert to title case and strip whitespace
    name = raw_name.strip().title()
    
    # Remove common legal suffixes for standardization
    suffixes = ['Inc.', 'Inc', 'LLC', 'Ltd.', 'Ltd', 'Corp.', 'Corp', 'Co.', 'Co', 
                'Limited', 'Corporation', 'Incorporated', 'Company']
    
    for suffix in suffixes:
        if name.endswith(f' {suffix}'):
            name = name[:-len(f' {suffix}')]
            break
    
    # Remove extra spaces and special characters
    name = re.sub(r'\s+', ' ', name)
    name = re.sub(r'[^\w\s&.-]', '', name)
    
    return name.strip()

def standardize_country(raw_country: str) -> str:
    """Standardize country names to ISO codes or full names"""
    if not raw_country:
        return ""
    
    country_mapping = {
        'usa': 'United States',
        'us': 'United States',
        'united states': 'United States',
        'uk': 'United Kingdom',
        'united kingdom': 'United Kingdom',
        'ca': 'Canada',
        'canada': 'Canada',
        'de': 'Germany',
        'germany': 'Germany',
        'fr': 'France',
        'france': 'France',
        'jp': 'Japan',
        'japan': 'Japan',
        'cn': 'China',
        'china': 'China',
        'in': 'India',
        'india': 'India'
    }
    
    country = raw_country.lower().strip()
    return country_mapping.get(country, raw_country.title())

def standardize_industry(raw_industry: str) -> str:
    """Standardize industry names"""
    if not raw_industry:
        return ""
    
    industry_mapping = {
        'tech': 'Technology',
        'technology': 'Technology',
        'finance': 'Financial Services',
        'fintech': 'Financial Technology',
        'healthcare': 'Healthcare',
        'manufacturing': 'Manufacturing',
        'retail': 'Retail',
        'consulting': 'Consulting',
        'real estate': 'Real Estate',
        'construction': 'Construction'
    }
    
    industry = raw_industry.lower().strip()
    return industry_mapping.get(industry, raw_industry.title())

def calculate_data_quality_score(company_data: dict) -> float:
    """Calculate data quality score based on completeness and standardization"""
    score = 0.0
    total_fields = 5
    
    # Required field completeness
    if company_data.get('raw_name'):
        score += 0.4
    if company_data.get('raw_address'):
        score += 0.2
    if company_data.get('raw_country'):
        score += 0.2
    if company_data.get('raw_industry'):
        score += 0.1
    if company_data.get('registration_number'):
        score += 0.1
    
    return round(score, 2)

def prepare_for_mongo(data: dict) -> dict:
    """Prepare data for MongoDB storage by converting datetime objects"""
    if isinstance(data.get('created_at'), datetime):
        data['created_at'] = data['created_at'].isoformat()
    if isinstance(data.get('updated_at'), datetime):
        data['updated_at'] = data['updated_at'].isoformat()
    return data

def parse_from_mongo(item: dict) -> dict:
    """Parse data from MongoDB by converting datetime strings"""
    if isinstance(item.get('created_at'), str):
        item['created_at'] = datetime.fromisoformat(item['created_at'].replace('Z', '+00:00'))
    if isinstance(item.get('updated_at'), str):
        item['updated_at'] = datetime.fromisoformat(item['updated_at'].replace('Z', '+00:00'))
    return item

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Entity Data Standardization & Risk Profiling System"}

@api_router.post("/companies", response_model=Company)
async def create_company(company_data: CompanyCreate):
    """Create a single company with data standardization"""
    try:
        # Create company object with standardization
        company_dict = company_data.dict()
        
        # Apply standardization
        company_dict['standardized_name'] = standardize_company_name(company_dict['raw_name'])
        company_dict['standardized_address'] = company_dict['raw_address']  # Could add address standardization later
        company_dict['standardized_country'] = standardize_country(company_dict.get('raw_country', ''))
        company_dict['standardized_industry'] = standardize_industry(company_dict.get('raw_industry', ''))
        
        # Calculate data quality score
        company_dict['data_quality_score'] = calculate_data_quality_score(company_dict)
        
        # Create Company object
        company = Company(**company_dict)
        
        # Prepare for MongoDB
        company_mongo = prepare_for_mongo(company.dict())
        
        # Insert into database
        await db.companies.insert_one(company_mongo)
        
        return company
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating company: {str(e)}")

@api_router.get("/companies", response_model=List[Company])
async def get_companies():
    """Get all companies"""
    try:
        companies = await db.companies.find().to_list(1000)
        return [Company(**parse_from_mongo(company)) for company in companies]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching companies: {str(e)}")

@api_router.post("/companies/upload", response_model=UploadResponse)
async def upload_csv(file: UploadFile = File(...)):
    """Upload CSV file and process company data"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed")
    
    try:
        # Read CSV content
        content = await file.read()
        csv_content = content.decode('utf-8')
        
        # Parse CSV
        csv_reader = csv.DictReader(io.StringIO(csv_content))
        
        companies_processed = 0
        companies_created = 0
        errors = []
        
        for row_num, row in enumerate(csv_reader, start=2):  # Start from row 2 (after header)
            try:
                companies_processed += 1
                
                # Extract and clean data
                raw_name = row.get('company_name', '').strip()
                if not raw_name:
                    errors.append(f"Row {row_num}: Missing company name")
                    continue
                
                # Create company data
                company_data = {
                    'raw_name': raw_name,
                    'raw_address': row.get('address', '').strip() or None,
                    'raw_country': row.get('country', '').strip() or None,
                    'raw_industry': row.get('industry', '').strip() or None,
                    'registration_number': row.get('registration_number', '').strip() or None,
                    'data_source': 'csv_upload'
                }
                
                # Apply standardization
                company_data['standardized_name'] = standardize_company_name(company_data['raw_name'])
                company_data['standardized_address'] = company_data['raw_address']
                company_data['standardized_country'] = standardize_country(company_data.get('raw_country', ''))
                company_data['standardized_industry'] = standardize_industry(company_data.get('raw_industry', ''))
                
                # Calculate data quality score
                company_data['data_quality_score'] = calculate_data_quality_score(company_data)
                
                # Create Company object
                company = Company(**company_data)
                
                # Prepare for MongoDB
                company_mongo = prepare_for_mongo(company.dict())
                
                # Insert into database
                await db.companies.insert_one(company_mongo)
                companies_created += 1
                
            except Exception as e:
                errors.append(f"Row {row_num}: {str(e)}")
                continue
        
        return UploadResponse(
            message=f"CSV processed successfully. {companies_created} companies created out of {companies_processed} processed.",
            companies_processed=companies_processed,
            companies_created=companies_created,
            errors=errors
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing CSV file: {str(e)}")

@api_router.post("/companies/mock-data")
async def generate_mock_data():
    """Generate mock company data for testing"""
    try:
        mock_companies = [
            {
                'raw_name': 'Acme Corporation Inc.',
                'raw_address': '123 Business St, New York, NY 10001',
                'raw_country': 'USA',
                'raw_industry': 'Technology',
                'registration_number': 'ACM123456789',
                'data_source': 'api_mock'
            },
            {
                'raw_name': 'Global Tech Solutions LLC',
                'raw_address': '456 Innovation Ave, San Francisco, CA 94102',
                'raw_country': 'US',
                'raw_industry': 'Tech',
                'registration_number': 'GTS987654321',
                'data_source': 'api_mock'
            },
            {
                'raw_name': 'European Manufacturing Ltd',
                'raw_address': '789 Factory Road, London, UK',
                'raw_country': 'United Kingdom',
                'raw_industry': 'Manufacturing',
                'registration_number': 'EM456789123',
                'data_source': 'api_mock'
            },
            {
                'raw_name': 'Financial Services Group',
                'raw_address': '321 Wall Street, New York, NY 10005',
                'raw_country': 'United States',
                'raw_industry': 'Finance',
                'registration_number': 'FSG654321987',
                'data_source': 'api_mock'
            },
            {
                'raw_name': 'Digital Innovations Co.',
                'raw_address': '555 Tech Park, Austin, TX 78701',
                'raw_country': 'USA',
                'raw_industry': 'Technology',
                'registration_number': 'DI111222333',
                'data_source': 'api_mock'
            }
        ]
        
        companies_created = 0
        
        for company_data in mock_companies:
            # Apply standardization
            company_data['standardized_name'] = standardize_company_name(company_data['raw_name'])
            company_data['standardized_address'] = company_data['raw_address']
            company_data['standardized_country'] = standardize_country(company_data.get('raw_country', ''))
            company_data['standardized_industry'] = standardize_industry(company_data.get('raw_industry', ''))
            
            # Calculate data quality score
            company_data['data_quality_score'] = calculate_data_quality_score(company_data)
            
            # Create Company object
            company = Company(**company_data)
            
            # Prepare for MongoDB
            company_mongo = prepare_for_mongo(company.dict())
            
            # Insert into database
            await db.companies.insert_one(company_mongo)
            companies_created += 1
        
        return {"message": f"Generated {companies_created} mock companies successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating mock data: {str(e)}")

@api_router.delete("/companies/clear")
async def clear_companies():
    """Clear all companies from database"""
    try:
        result = await db.companies.delete_many({})
        return {"message": f"Deleted {result.deleted_count} companies"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing companies: {str(e)}")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()