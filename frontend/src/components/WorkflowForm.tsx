/**
 * Form component for workflow generation
 */
import { useState } from 'react';

interface WorkflowFormProps {
  onGenerate: (prompt: string, recipeType?: string) => void;
  isGenerating: boolean;
}

const RECIPE_TYPES = [
  { value: '', label: 'Auto-detect' },
  { value: 'inbox_automation', label: 'Inbox Automation' },
  { value: 'content_sandbox', label: 'Content Sandbox' },
  { value: 'data_sync', label: 'Data Synchronization' },
  { value: 'notification', label: 'Notifications' },
  { value: 'scheduled_task', label: 'Scheduled Task' },
];

export default function WorkflowForm({ onGenerate, isGenerating }: WorkflowFormProps) {
  const [prompt, setPrompt] = useState('');
  const [recipeType, setRecipeType] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (prompt.trim()) {
      onGenerate(prompt, recipeType || undefined);
    }
  };

  const examplePrompts = [
    'Send me a Slack message every day at 9 AM with a summary of my unread Gmail emails',
    'When I receive an email with "invoice" in the subject, save the attachment to Google Drive and notify me on Slack',
    'Every Monday at 10 AM, fetch data from my CRM API and update a Google Sheet',
  ];

  const loadExample = (example: string) => {
    setPrompt(example);
  };

  return (
    <div className="card max-w-3xl mx-auto">
      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Prompt Input */}
        <div>
          <label htmlFor="prompt" className="block text-sm font-medium text-gray-700 mb-2">
            Describe your workflow
          </label>
          <textarea
            id="prompt"
            rows={6}
            className="input-field resize-none"
            placeholder="Example: Send me a daily email digest of my team's Slack messages..."
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            disabled={isGenerating}
            required
          />
        </div>

        {/* Recipe Type */}
        <div>
          <label htmlFor="recipeType" className="block text-sm font-medium text-gray-700 mb-2">
            Workflow Type (Optional)
          </label>
          <select
            id="recipeType"
            className="input-field"
            value={recipeType}
            onChange={(e) => setRecipeType(e.target.value)}
            disabled={isGenerating}
          >
            {RECIPE_TYPES.map((type) => (
              <option key={type.value} value={type.value}>
                {type.label}
              </option>
            ))}
          </select>
        </div>

        {/* Example Prompts */}
        <div>
          <p className="text-sm font-medium text-gray-700 mb-2">Example prompts:</p>
          <div className="space-y-2">
            {examplePrompts.map((example, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => loadExample(example)}
                className="text-sm text-blue-600 hover:text-blue-800 hover:underline text-left block"
                disabled={isGenerating}
              >
                • {example}
              </button>
            ))}
          </div>
        </div>

        {/* Submit Button */}
        <button
          type="submit"
          className="btn-primary w-full"
          disabled={isGenerating || !prompt.trim()}
        >
          {isGenerating ? (
            <span className="flex items-center justify-center">
              <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              Generating...
            </span>
          ) : (
            'Generate Workflow'
          )}
        </button>
      </form>
    </div>
  );
}
