/**
 * Playwright Test for DigiSF AutoDS Frontend
 * Tests that the frontend loads correctly and all components work
 */

const { chromium } = require('playwright');
const path = require('path');

async function testFrontend() {
    console.log('Starting DigiSF AutoDS Frontend Test...\n');
    
    const browser = await chromium.launch({ headless: true });
    const context = await browser.newContext();
    const page = await context.newPage();
    
    // Collect console messages
    const consoleMessages = [];
    const consoleErrors = [];
    
    page.on('console', msg => {
        const text = msg.text();
        consoleMessages.push(`[${msg.type()}] ${text}`);
        if (msg.type() === 'error') {
            consoleErrors.push(text);
        }
    });
    
    page.on('pageerror', error => {
        consoleErrors.push(`Page Error: ${error.message}`);
    });
    
    try {
        // Navigate to the test HTML file
        const testFilePath = path.join(__dirname, 'digisf_autods', 'app', 'templates', 'index.html');
        await page.goto(`file://${testFilePath}`, { waitUntil: 'domcontentloaded' });
        
        console.log('✓ Page loaded successfully\n');
        
        // Test 1: Check that main elements exist
        console.log('Testing element presence...');
        
        const appContainer = await page.$('.app-container');
        console.log(appContainer ? '✓ App container present' : '✗ App container missing');
        
        const sidebar = await page.$('.sidebar');
        console.log(sidebar ? '✓ Sidebar present' : '✗ Sidebar missing');
        
        const mainContent = await page.$('.main-content');
        console.log(mainContent ? '✓ Main content present' : '✗ Main content missing');
        
        const chatView = await page.$('#chat-view');
        console.log(chatView ? '✓ Chat view present' : '✗ Chat view missing');
        
        const uploadView = await page.$('#upload-view');
        console.log(uploadView ? '✓ Upload view present' : '✗ Upload view missing');
        
        const datasetsView = await page.$('#datasets-view');
        console.log(datasetsView ? '✓ Datasets view present' : '✗ Datasets view missing');
        
        const analysisView = await page.$('#analysis-view');
        console.log(analysisView ? '✓ Analysis view present' : '✗ Analysis view missing');
        
        const logsView = await page.$('#logs-view');
        console.log(logsView ? '✓ Logs view present' : '✗ Logs view missing');
        
        // Test 2: Check sidebar elements
        console.log('\nTesting sidebar...');
        
        const navItems = await page.$$('.nav-item');
        console.log(`✓ Navigation items: ${navItems.length} found`);
        
        const logo = await page.$('.logo');
        console.log(logo ? '✓ Logo present' : '✗ Logo missing');
        
        const statusIndicator = await page.$('.status-indicator');
        console.log(statusIndicator ? '✓ Status indicator present' : '✗ Status indicator missing');
        
        // Test 3: Check chat elements
        console.log('\nTesting chat interface...');
        
        const chatMessages = await page.$('#chat-messages');
        console.log(chatMessages ? '✓ Chat messages container present' : '✗ Chat messages container missing');
        
        const chatInput = await page.$('#chat-input');
        console.log(chatInput ? '✓ Chat input present' : '✗ Chat input missing');
        
        const sendBtn = await page.$('#send-btn');
        console.log(sendBtn ? '✓ Send button present' : '✗ Send button missing');
        
        const chatSuggestions = await page.$('#chat-suggestions');
        console.log(chatSuggestions ? '✓ Chat suggestions present' : '✗ Chat suggestions missing');
        
        const suggestionChips = await page.$$('.suggestion-chip');
        console.log(`✓ Suggestion chips: ${suggestionChips.length} found`);
        
        // Test 4: Check upload elements
        console.log('\nTesting upload interface...');
        
        const uploadZone = await page.$('#upload-zone');
        console.log(uploadZone ? '✓ Upload zone present' : '✗ Upload zone missing');
        
        const fileInput = await page.$('#file-input');
        console.log(fileInput ? '✓ File input present' : '✗ File input missing');
        
        const browseBtn = await page.$('#browse-btn');
        console.log(browseBtn ? '✓ Browse button present' : '✗ Browse button missing');
        
        // Test 5: Check context sidebar
        console.log('\nTesting context sidebar...');
        
        const contextSidebar = await page.$('#context-sidebar');
        console.log(contextSidebar ? '✓ Context sidebar present' : '✗ Context sidebar missing');
        
        const activeDataset = await page.$('#active-dataset');
        console.log(activeDataset ? '✓ Active dataset card present' : '✗ Active dataset card missing');
        
        const actionButtons = await page.$$('.action-btn');
        console.log(`✓ Action buttons: ${actionButtons.length} found`);
        
        const statsGrid = await page.$('#dataset-stats');
        console.log(statsGrid ? '✓ Stats grid present' : '✗ Stats grid missing');
        
        // Test 6: Check header elements
        console.log('\nTesting header...');
        
        const mainHeader = await page.$('.main-header');
        console.log(mainHeader ? '✓ Main header present' : '✗ Main header missing');
        
        const pageTitle = await page.$('#page-title');
        console.log(pageTitle ? '✓ Page title present' : '✗ Page title missing');
        
        const newSessionBtn = await page.$('#new-session-btn');
        console.log(newSessionBtn ? '✓ New session button present' : '✗ New session button missing');
        
        // Test 7: Check CSS files loaded
        console.log('\nTesting CSS files...');
        
        const cssLinks = await page.$$('link[rel="stylesheet"]');
        console.log(`✓ CSS files: ${cssLinks.length} linked`);
        
        // Test 8: Check JavaScript files referenced
        console.log('\nTesting JavaScript references...');
        
        const jsScripts = await page.$$('script[src]');
        console.log(`✓ JavaScript files: ${jsScripts.length} referenced`);
        
        // Report console messages
        console.log('\n' + '='.repeat(50));
        console.log('Console Output:');
        console.log('='.repeat(50));
        
        if (consoleMessages.length > 0) {
            consoleMessages.forEach(msg => console.log(msg));
        } else {
            console.log('No console messages');
        }
        
        if (consoleErrors.length > 0) {
            console.log('\n✗ Console Errors Found:');
            consoleErrors.forEach(err => console.log(`  - ${err}`));
        } else {
            console.log('\n✓ No console errors');
        }
        
        // Final summary
        console.log('\n' + '='.repeat(50));
        console.log('Test Summary:');
        console.log('='.repeat(50));
        
        const criticalElements = [
            appContainer, sidebar, mainContent, chatView,
            uploadView, datasetsView, analysisView, logsView,
            chatMessages, chatInput, uploadZone, contextSidebar
        ];
        
        const elementsPresent = criticalElements.filter(el => el !== null).length;
        const elementsTotal = criticalElements.length;
        
        console.log(`Critical Elements Present: ${elementsPresent}/${elementsTotal}`);
        console.log(`Console Errors: ${consoleErrors.length}`);
        console.log(`Test Result: ${consoleErrors.length === 0 && elementsPresent === elementsTotal ? '✓ PASSED' : '✗ FAILED'}`);
        
        if (consoleErrors.length > 0) {
            console.log('\nTip: Some errors may be expected if backend is not running.');
            console.log('The frontend should still load correctly.');
        }
        
    } catch (error) {
        console.error('Test failed with error:', error.message);
    } finally {
        await browser.close();
    }
}

// Run the test
testFrontend().catch(console.error);
