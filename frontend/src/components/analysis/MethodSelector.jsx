/**
 * Method Selector Component
 * Allows users to select analysis methods
 */
import React from 'react';
import { Brain, Sparkles, Globe } from 'lucide-react';
import { Checkbox } from '@/components/ui/checkbox';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';

const METHODS = [
  {
    id: 'domain',
    label: 'Domain-Based Logic',
    description: 'Fast analysis using domain extensions (.uk, .jp, .com, etc.)',
    icon: null,
    borderColor: 'border-gray-200',
    bgColor: '',
    badge: null
  },
  {
    id: 'ai_claude',
    label: 'AI Analysis - Claude Sonnet 4',
    description: 'Advanced AI-powered analysis with detailed reasoning',
    icon: Brain,
    borderColor: 'border-indigo-200',
    bgColor: 'bg-indigo-50/50',
    badge: { text: 'Recommended', className: 'ml-2' }
  },
  {
    id: 'ai_gemini',
    label: 'AI Analysis - Gemini 2.5 Pro',
    description: "Google's latest AI model for comprehensive analysis",
    icon: Sparkles,
    borderColor: 'border-purple-200',
    bgColor: 'bg-purple-50/50',
    badge: null
  },
  {
    id: 'ai_claude_research',
    label: 'AI + Web Research - Claude Sonnet 4',
    description: 'Scrapes company website for real context before AI analysis',
    icon: Globe,
    borderColor: 'border-emerald-200',
    bgColor: 'bg-emerald-50/50',
    badge: { text: 'New', className: 'ml-2 bg-emerald-100' }
  },
  {
    id: 'ai_gemini_research',
    label: 'AI + Web Research - Gemini 2.5 Pro',
    description: 'Combines Gemini AI with live website scraping',
    icon: Globe,
    borderColor: 'border-teal-200',
    bgColor: 'bg-teal-50/50',
    badge: { text: 'New', className: 'ml-2 bg-teal-100' }
  },
  {
    id: 'ai_openai',
    label: 'AI Analysis - ChatGPT (GPT-4o)',
    description: "OpenAI's GPT-4o for comprehensive analysis",
    icon: Brain,
    borderColor: 'border-blue-200',
    bgColor: 'bg-blue-50/50',
    badge: null
  },
  {
    id: 'ai_openai_research',
    label: 'AI + Web Research - ChatGPT (GPT-4o)',
    description: 'Combines GPT-4o with live website scraping',
    icon: Globe,
    borderColor: 'border-cyan-200',
    bgColor: 'bg-cyan-50/50',
    badge: { text: 'New', className: 'ml-2 bg-cyan-100' }
  }
];

const MethodSelector = ({ selectedMethods, onMethodToggle }) => {
  const toggleMethod = (method) => {
    onMethodToggle(
      selectedMethods.includes(method)
        ? selectedMethods.filter(m => m !== method)
        : [...selectedMethods, method]
    );
  };

  return (
    <div className="space-y-3">
      <Label className="text-base font-semibold">Detection Methods</Label>
      <div className="grid gap-4">
        {METHODS.map((method) => {
          const Icon = method.icon;
          return (
            <div
              key={method.id}
              className={`flex items-start space-x-3 p-4 rounded-lg border-2 ${method.borderColor} ${method.bgColor} hover:border-opacity-80 transition-colors`}
            >
              <Checkbox
                id={method.id}
                checked={selectedMethods.includes(method.id)}
                onCheckedChange={() => toggleMethod(method.id)}
                data-testid={`method-${method.id.replace('_', '-')}`}
              />
              <div className="flex-1">
                <Label htmlFor={method.id} className="text-base font-medium cursor-pointer flex items-center gap-2">
                  {Icon && <Icon className="w-4 h-4" />}
                  {method.label}
                  {method.badge && (
                    <Badge variant="secondary" className={method.badge.className}>
                      {method.badge.text}
                    </Badge>
                  )}
                </Label>
                <p className="text-sm text-gray-600 mt-1">
                  {method.description}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default MethodSelector;
