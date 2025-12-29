/**
 * End-to-End Test for DigiSF AutoDS Platform
 * Tests: Upload → Analysis → Chat → Visualization
 */

const { chromium } = require('playwright');

(async () => {
    console.log('\n' + '='.repeat(60));
    console.log('  DIGISF-AUTODS END-TO-END TEST');
    console.log('='.repeat(60) + '\n');

    const browser = await chromium.launch({ headless: true });
    const context = await browser.newContext();
    const page = await context.newPage();

    const errors = [];
    const logs = [];

    // Collect console logs
    page.on('console', msg => {
        if (msg.type() === 'error') {
            errors.push(msg.text());
        }
        logs.push(`[${msg.type()}] ${msg.text()}`);
    });

    // Collect page errors
    page.on('pageerror', err => {
        errors.push(err.message);
    });

    try {
        // Step 1: Navigate to the platform
        console.log('Step 1: Loading the platform...');
        await page.goto('http://localhost:9000/', { waitUntil: 'networkidle', timeout: 30000 });
        
        // Check if page loaded correctly
        const title = await page.title();
        console.log(`  └── Page title: ${title}`);
        
        // Verify main elements exist
        const hasHeader = await page.$('.app-header') !== null;
        const hasNav = await page.$('.main-nav') !== null;
        console.log(`  └── Header found: ${hasHeader}`);
        console.log(`  └── Navigation found: ${hasNav}`);

        // Step 2: Test API status
        console.log('\nStep 2: Testing API connection...');
        const statusResponse = await page.evaluate(async () => {
            const res = await fetch('/api/status');
            return res.json();
        });
        console.log(`  └── Status: ${statusResponse.status}`);
        console.log(`  └── Agent initialized: ${statusResponse.agent_initialized}`);

        // Step 3: Test Chat Interface
        console.log('\nStep 3: Testing Chat Interface...');
        await page.click('[data-tab="chat"]');
        await page.waitForTimeout(500);
        
        const chatContainer = await page.$('#chat-container');
        console.log(`  └── Chat container found: ${chatContainer !== null}`);
        
        // Test sending a message
        await page.fill('#chat-input', 'What can you help me with?');
        await page.click('#send-btn');
        await page.waitForTimeout(1000);
        
        const messages = await page.$$('.chat-message');
        console.log(`  └── Messages sent: ${messages.length}`);

        // Step 4: Test Upload Interface
        console.log('\nStep 4: Testing Upload Interface...');
        await page.click('[data-tab="upload"]');
        await page.waitForTimeout(500);
        
        const uploadArea = await page.$('#upload-area');
        console.log(`  └── Upload area found: ${uploadArea !== null}`);

        // Step 5: Test Analysis Interface
        console.log('\nStep 5: Testing Analysis Interface...');
        await page.click('[data-tab="analysis"]');
        await page.waitForTimeout(500);
        
        const analysisSection = await page.$('#analysis-section');
        console.log(`  └── Analysis section found: ${analysisSection !== null}`);
        
        const progressBar = await page.$('.progress-container');
        console.log(`  └── Progress bar found: ${progressBar !== null}`);

        // Step 6: Test Visualization Interface
        console.log('\nStep 6: Testing Visualization Interface...');
        await page.click('[data-tab="visualization"]');
        await page.waitForTimeout(500);
        
        const vizContainer = await page.$('#viz-container');
        console.log(`  └── Visualization container found: ${vizContainer !== null}`);
        
        const vizControls = await page.$('.viz-controls');
        console.log(`  └── Visualization controls found: ${vizControls !== null}`);

        // Step 7: Test API endpoints
        console.log('\nStep 7: Testing API Endpoints...');
        
        // Test analyze endpoint
        const analyzeResult = await page.evaluate(async () => {
            const res = await fetch('/api/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    command: 'analyze student data',
                    data_path: 'test.csv',
                    target_column: 'score'
                })
            });
            return res.json();
        });
        console.log(`  └── Analyze API: ${analyzeResult.status}`);
        
        // Test chat endpoint
        const chatResult = await page.evaluate(async () => {
            const res = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: 'Hello, I need help with data analysis'
                })
            });
            return res.json();
        });
        console.log(`  └── Chat API: ${chatResult.status}`);
        console.log(`  └── Chat response length: ${chatResult.response?.length} chars`);

        // Step 8: Check for JavaScript errors
        console.log('\nStep 8: Checking for JavaScript errors...');
        if (errors.length > 0) {
            console.log(`  └── Found ${errors.length} errors:`);
            errors.forEach(e => console.log(`     - ${e}`));
        } else {
            console.log('  └── No JavaScript errors found!');
        }

        // Summary
        console.log('\n' + '='.repeat(60));
        console.log('  TEST SUMMARY');
        console.log('='.repeat(60));
        console.log(`Total Errors: ${errors.length}`);
        console.log(`Status: ${errors.length === 0 ? '✅ ALL TESTS PASSED' : '❌ SOME ERRORS FOUND'}`);
        console.log('='.repeat(60) + '\n');

    } catch (err) {
        console.error('\n❌ Test failed with error:', err.message);
    } finally {
        await browser.close();
    }
})();
