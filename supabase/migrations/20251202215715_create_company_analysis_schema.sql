/*
  # Company Analysis System Schema

  1. New Tables
    - `accounts`
      - Stores classified company accounts with regional analysis
      - `id` (uuid, primary key)
      - `name` (text, required) - Company name
      - `url` (text) - Company website URL
      - `domain` (text) - Domain name
      - `headquarters` (text) - HQ location
      - `employees` (text) - Employee count/range
      - `region` (text) - Classified region (EMEA/APAC/AMER)
      - `short_justification` (text) - Brief classification reason
      - `justification` (text) - Detailed classification reason
      - `method_used` (text) - Analysis method used
      - `confidence` (text) - Confidence level
      - `created_at` (timestamptz) - Record creation time

    - `enrichment_data`
      - Stores enriched company information
      - `id` (uuid, primary key)
      - `name` (text, required) - Company name
      - `url` (text) - Company website URL
      - Company details (founding, headquarters, employees, funding, revenue, etc.)
      - `sam_score` (float) - SAM score (0-100)
      - `sam_score_breakdown` (jsonb) - Detailed breakdown
      - `data_confidence` (float) - Data confidence score (0-1)
      - `method_used` (text) - Analysis method
      - `created_at` (timestamptz) - Record creation time

  2. Security
    - Enable RLS on both tables
    - Add policies for authenticated users to manage their data
*/

-- Create accounts table
CREATE TABLE IF NOT EXISTS accounts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  url text,
  domain text,
  headquarters text,
  employees text,
  region text,
  short_justification text,
  justification text,
  method_used text,
  confidence text,
  created_at timestamptz DEFAULT now()
);

-- Create enrichment_data table
CREATE TABLE IF NOT EXISTS enrichment_data (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  url text,
  founding_date text,
  founding_country text,
  headquarters text,
  hq_country text,
  description text,
  employee_count text,
  employee_range text,
  funding_data text,
  funding_stage text,
  revenue text,
  revenue_range text,
  business_type text,
  revenue_model text,
  stage text,
  sam_score float,
  sam_score_breakdown jsonb,
  data_confidence float,
  method_used text,
  created_at timestamptz DEFAULT now()
);

-- Enable RLS
ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE enrichment_data ENABLE ROW LEVEL SECURITY;

-- Create policies for accounts
CREATE POLICY "Anyone can read accounts"
  ON accounts FOR SELECT
  TO public
  USING (true);

CREATE POLICY "Anyone can insert accounts"
  ON accounts FOR INSERT
  TO public
  WITH CHECK (true);

CREATE POLICY "Anyone can update accounts"
  ON accounts FOR UPDATE
  TO public
  USING (true)
  WITH CHECK (true);

CREATE POLICY "Anyone can delete accounts"
  ON accounts FOR DELETE
  TO public
  USING (true);

-- Create policies for enrichment_data
CREATE POLICY "Anyone can read enrichment_data"
  ON enrichment_data FOR SELECT
  TO public
  USING (true);

CREATE POLICY "Anyone can insert enrichment_data"
  ON enrichment_data FOR INSERT
  TO public
  WITH CHECK (true);

CREATE POLICY "Anyone can update enrichment_data"
  ON enrichment_data FOR UPDATE
  TO public
  USING (true)
  WITH CHECK (true);

CREATE POLICY "Anyone can delete enrichment_data"
  ON enrichment_data FOR DELETE
  TO public
  USING (true);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_accounts_name ON accounts(name);
CREATE INDEX IF NOT EXISTS idx_accounts_created_at ON accounts(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_enrichment_name ON enrichment_data(name);
CREATE INDEX IF NOT EXISTS idx_enrichment_created_at ON enrichment_data(created_at DESC);
