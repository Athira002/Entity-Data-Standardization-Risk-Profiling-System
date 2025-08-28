import React, { useState, useEffect } from 'react';
import './App.css';
import axios from 'axios';
import { Button } from './components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Upload, Database, FileSpreadsheet, Building2, TrendingUp, AlertCircle } from 'lucide-react';
import { Alert, AlertDescription } from './components/ui/alert';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [companies, setCompanies] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploadResponse, setUploadResponse] = useState(null);
  const [error, setError] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);

  // Fetch companies on component mount
  useEffect(() => {
    fetchCompanies();
  }, []);

  const fetchCompanies = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/companies`);
      setCompanies(response.data);
      setError('');
    } catch (err) {
      console.error('Error fetching companies:', err);
      setError('Failed to fetch companies');
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    if (!file.name.endsWith('.csv')) {
      setError('Please select a CSV file');
      return;
    }

    setSelectedFile(file);
    
    try {
      setLoading(true);
      setError('');
      
      const formData = new FormData();
      formData.append('file', file);
      
      const response = await axios.post(`${API}/companies/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      
      setUploadResponse(response.data);
      await fetchCompanies(); // Refresh the companies list
      
    } catch (err) {
      console.error('Error uploading file:', err);
      setError(err.response?.data?.detail || 'Failed to upload file');
    } finally {
      setLoading(false);
    }
  };

  const generateMockData = async () => {
    try {
      setLoading(true);
      setError('');
      
      const response = await axios.post(`${API}/companies/mock-data`);
      setUploadResponse({ message: response.data.message, companies_processed: 5, companies_created: 5, errors: [] });
      await fetchCompanies(); // Refresh the companies list
      
    } catch (err) {
      console.error('Error generating mock data:', err);
      setError(err.response?.data?.detail || 'Failed to generate mock data');
    } finally {
      setLoading(false);
    }
  };

  const clearAllCompanies = async () => {
    if (!window.confirm('Are you sure you want to clear all companies?')) {
      return;
    }
    
    try {
      setLoading(true);
      setError('');
      
      await axios.delete(`${API}/companies/clear`);
      setUploadResponse(null);
      await fetchCompanies(); // Refresh the companies list
      
    } catch (err) {
      console.error('Error clearing companies:', err);
      setError(err.response?.data?.detail || 'Failed to clear companies');
    } finally {
      setLoading(false);
    }
  };

  const getQualityColor = (score) => {
    if (score >= 0.8) return 'bg-emerald-100 text-emerald-800 border-emerald-200';
    if (score >= 0.6) return 'bg-yellow-100 text-yellow-800 border-yellow-200';
    return 'bg-red-100 text-red-800 border-red-200';
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-100">
      <div className="container mx-auto px-6 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="flex items-center justify-center mb-4">
            <Building2 className="h-8 w-8 text-indigo-600 mr-3" />
            <h1 className="text-4xl font-bold text-slate-800">Entity Data Standardization</h1>
          </div>
          <p className="text-lg text-slate-600 max-w-2xl mx-auto">
            Upload, standardize, and manage company data with intelligent processing and risk profiling
          </p>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <Card className="border-0 shadow-lg bg-white/70 backdrop-blur-sm">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Total Companies</CardTitle>
              <Database className="h-4 w-4 text-slate-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-slate-800">{companies.length}</div>
            </CardContent>
          </Card>
          
          <Card className="border-0 shadow-lg bg-white/70 backdrop-blur-sm">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">High Quality</CardTitle>
              <TrendingUp className="h-4 w-4 text-emerald-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-slate-800">
                {companies.filter(c => c.data_quality_score >= 0.8).length}
              </div>
            </CardContent>
          </Card>
          
          <Card className="border-0 shadow-lg bg-white/70 backdrop-blur-sm">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Data Sources</CardTitle>
              <FileSpreadsheet className="h-4 w-4 text-slate-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-slate-800">
                {new Set(companies.map(c => c.data_source)).size}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Action Cards */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          {/* Upload Section */}
          <Card className="border-0 shadow-xl bg-white/80 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="flex items-center text-slate-800">
                <Upload className="h-5 w-5 mr-2 text-indigo-600" />
                Upload CSV Data
              </CardTitle>
              <CardDescription>
                Upload a CSV file with company data. Expected columns: company_name, address, country, industry, registration_number
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-center w-full">
                <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-indigo-300 border-dashed rounded-xl cursor-pointer bg-indigo-50 hover:bg-indigo-100 transition-all duration-200">
                  <div className="flex flex-col items-center justify-center pt-5 pb-6">
                    <Upload className="w-8 h-8 mb-2 text-indigo-500" />
                    <p className="mb-2 text-sm text-indigo-600">
                      <span className="font-semibold">Click to upload</span> or drag and drop
                    </p>
                    <p className="text-xs text-indigo-500">CSV files only</p>
                  </div>
                  <input
                    type="file"
                    className="hidden"
                    accept=".csv"
                    onChange={handleFileUpload}
                    disabled={loading}
                  />
                </label>
              </div>
              
              {selectedFile && (
                <div className="text-sm text-slate-600">
                  Selected: {selectedFile.name}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Mock Data Section */}
          <Card className="border-0 shadow-xl bg-white/80 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="flex items-center text-slate-800">
                <Database className="h-5 w-5 mr-2 text-indigo-600" />
                Test Data
              </CardTitle>
              <CardDescription>
                Generate sample company data for testing the standardization system
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <Button 
                onClick={generateMockData} 
                disabled={loading}
                className="w-full bg-indigo-600 hover:bg-indigo-700 text-white transition-all duration-200"
              >
                Generate Mock Data
              </Button>
              
              <Button 
                onClick={clearAllCompanies} 
                disabled={loading}
                variant="outline"
                className="w-full border-red-200 text-red-600 hover:bg-red-50 transition-all duration-200"
              >
                Clear All Data
              </Button>
            </CardContent>
          </Card>
        </div>

        {/* Upload Response */}
        {uploadResponse && (
          <Alert className="mb-6 border-emerald-200 bg-emerald-50">
            <AlertCircle className="h-4 w-4 text-emerald-600" />
            <AlertDescription className="text-emerald-800">
              {uploadResponse.message}
              {uploadResponse.errors.length > 0 && (
                <div className="mt-2">
                  <strong>Errors:</strong>
                  <ul className="list-disc list-inside mt-1">
                    {uploadResponse.errors.slice(0, 5).map((error, index) => (
                      <li key={index} className="text-sm">{error}</li>
                    ))}
                  </ul>
                  {uploadResponse.errors.length > 5 && (
                    <p className="text-sm">... and {uploadResponse.errors.length - 5} more errors</p>
                  )}
                </div>
              )}
            </AlertDescription>
          </Alert>
        )}

        {/* Error Display */}
        {error && (
          <Alert className="mb-6 border-red-200 bg-red-50">
            <AlertCircle className="h-4 w-4 text-red-600" />
            <AlertDescription className="text-red-800">{error}</AlertDescription>
          </Alert>
        )}

        {/* Companies Table */}
        <Card className="border-0 shadow-xl bg-white/80 backdrop-blur-sm">
          <CardHeader>
            <CardTitle className="text-slate-800">Standardized Company Data</CardTitle>
            <CardDescription>
              View and manage standardized company information with data quality scores
            </CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center py-8">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600 mx-auto"></div>
                <p className="mt-2 text-slate-600">Loading...</p>
              </div>
            ) : companies.length === 0 ? (
              <div className="text-center py-8 text-slate-500">
                No companies found. Upload a CSV file or generate mock data to get started.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <div className="grid gap-4">
                  {companies.map((company) => (
                    <div key={company.id} className="border rounded-lg p-4 bg-slate-50/50 hover:bg-slate-50 transition-all duration-200">
                      <div className="flex flex-col lg:flex-row lg:items-center justify-between mb-3">
                        <div>
                          <h3 className="font-semibold text-slate-800 text-lg">{company.standardized_name}</h3>
                          {company.raw_name !== company.standardized_name && (
                            <p className="text-sm text-slate-500">Original: {company.raw_name}</p>
                          )}
                        </div>
                        <div className="flex items-center space-x-2 mt-2 lg:mt-0">
                          <Badge className={`${getQualityColor(company.data_quality_score)} border`}>
                            Quality: {Math.round(company.data_quality_score * 100)}%
                          </Badge>
                          <Badge variant="outline" className="border-slate-200 text-slate-600">
                            {company.data_source}
                          </Badge>
                        </div>
                      </div>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3 text-sm">
                        <div>
                          <span className="font-medium text-slate-600">Country:</span>
                          <p className="text-slate-800">{company.standardized_country || 'Not specified'}</p>
                        </div>
                        <div>
                          <span className="font-medium text-slate-600">Industry:</span>
                          <p className="text-slate-800">{company.standardized_industry || 'Not specified'}</p>
                        </div>
                        <div>
                          <span className="font-medium text-slate-600">Registration:</span>
                          <p className="text-slate-800">{company.registration_number || 'Not provided'}</p>
                        </div>
                        <div>
                          <span className="font-medium text-slate-600">Created:</span>
                          <p className="text-slate-800">
                            {new Date(company.created_at).toLocaleDateString()}
                          </p>
                        </div>
                      </div>
                      
                      {company.standardized_address && (
                        <div className="mt-3 pt-3 border-t border-slate-200">
                          <span className="font-medium text-slate-600">Address:</span>
                          <p className="text-slate-800 text-sm">{company.standardized_address}</p>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default App;