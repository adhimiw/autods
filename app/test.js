/**
 * Playwright Test for MS-DOS PokéDex CSS
 * Tests that all CSS components render correctly
 */

const { chromium } = require('playwright');
const path = require('path');

async function testCSS() {
    console.log('Starting CSS test...\n');
    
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
        // Navigate to the test page
        const testFilePath = path.join(__dirname, 'test.html');
        await page.goto(`file://${testFilePath}`, { waitUntil: 'networkidle' });
        
        console.log('✓ Page loaded successfully\n');
        
        // Test 1: Check that main elements exist
        console.log('Testing element presence...');
        
        const header = await page.$('.app-header h1');
        console.log(header ? '✓ Header present' : '✗ Header missing');
        
        const navButtons = await page.$$('.nav-btn');
        console.log(`✓ Navigation buttons: ${navButtons.length} found`);
        
        const retroCards = await page.$$('.retro-card');
        console.log(`✓ Retro cards: ${retroCards.length} found`);
        
        const scanlines = await page.$('.scanlines');
        console.log(scanlines ? '✓ Scanlines overlay present' : '✗ Scanlines missing');
        
        const pokedexScreen = await page.$('.pokedex-screen');
        console.log(pokedexScreen ? '✓ PokéDex screen present' : '✗ PokéDex screen missing');
        
        const chatContainer = await page.$('.chat-container');
        console.log(chatContainer ? '✓ Chat container present' : '✗ Chat container missing');
        
        const uploadContainer = await page.$('.upload-container');
        console.log(uploadContainer ? '✓ Upload container present' : '✗ Upload container missing');
        
        const logConsole = await page.$('.log-console');
        console.log(logConsole ? '✓ Log console present' : '✗ Log console missing');
        
        // Test 2: Check CSS animations
        console.log('\nTesting CSS animations...');
        
        const hasAnimations = await page.evaluate(() => {
            const styles = document.styleSheets;
            let animationCount = 0;
            for (const sheet of styles) {
                try {
                    for (const rule of sheet.cssRules) {
                        if (rule.type === CSSRule.KEYFRAMES_RULE) {
                            animationCount++;
                        }
                    }
                } catch (e) {
                    // Ignore CORS errors
                }
            }
            return animationCount;
        });
        
        console.log(`✓ CSS animations found: ${hasAnimations}`);
        
        // Test 3: Check Pokemon list
        console.log('\nTesting Pokemon list...');
        
        const pokemonItems = await page.$$('.pokemon-item');
        console.log(`✓ Pokemon items: ${pokemonItems.length} found`);
        
        const selectedItem = await page.$('.pokemon-item.selected');
        console.log(selectedItem ? '✓ Selected item styling present' : '✗ Selected item missing');
        
        // Test 4: Check stat bars
        console.log('\nTesting stat bars...');
        
        const statBars = await page.$$('.stat-bar');
        console.log(`✓ Stat bars: ${statBars.length} found`);
        
        // Test 5: Check type badges
        console.log('\nTesting type badges...');
        
        const typeBadges = await page.$$('.type-badge');
        console.log(`✓ Type badges: ${typeBadges.length} found`);
        
        // Test 6: Check chat messages
        console.log('\nTesting chat interface...');
        
        const chatMessages = await page.$$('.chat-message');
        console.log(`✓ Chat messages: ${chatMessages.length} found`);
        
        const userMessages = await page.$$('.chat-message.user');
        const assistantMessages = await page.$$('.chat-message.assistant');
        console.log(`  - User messages: ${userMessages.length}`);
        console.log(`  - Assistant messages: ${assistantMessages.length}`);
        
        // Test 7: Check upload components
        console.log('\nTesting upload interface...');
        
        const dropZone = await page.$('.drop-zone');
        console.log(dropZone ? '✓ Drop zone present' : '✗ Drop zone missing');
        
        const formatTags = await page.$$('.format-tag');
        console.log(`✓ Format tags: ${formatTags.length} found`);
        
        // Test 8: Check log entries
        console.log('\nTesting log console...');
        
        const logEntries = await page.$$('.log-entry');
        console.log(`✓ Log entries: ${logEntries.length} found`);
        
        // Check different log levels
        const infoLogs = await page.$$('.log-level.info');
        const warningLogs = await page.$$('.log-level.warning');
        const errorLogs = await page.$$('.log-level.error');
        console.log(`  - Info logs: ${infoLogs.length}`);
        console.log(`  - Warning logs: ${warningLogs.length}`);
        console.log(`  - Error logs: ${errorLogs.length}`);
        
        // Test 9: Check buttons
        console.log('\nTesting buttons...');
        
        const retroBtns = await page.$$('.retro-btn');
        console.log(`✓ Retro buttons: ${retroBtns.length} found`);
        
        const navBtns = await page.$$('.nav-btn');
        console.log(`✓ Nav buttons: ${navBtns.length} found`);
        
        // Test 10: Check status badges
        console.log('\nTesting status badges...');
        
        const statusBadges = await page.$$('.status-badge');
        console.log(`✓ Status badges: ${statusBadges.length} found`);
        
        // Report console errors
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
        
        const allElements = [
            header, scanlines, pokedexScreen, chatContainer, 
            uploadContainer, logConsole, dropZone
        ];
        
        const elementsPresent = allElements.filter(el => el !== null).length;
        const elementsTotal = allElements.length;
        
        console.log(`Elements Present: ${elementsPresent}/${elementsTotal}`);
        console.log(`Console Errors: ${consoleErrors.length}`);
        console.log(`Test Result: ${consoleErrors.length === 0 && elementsPresent === elementsTotal ? '✓ PASSED' : '✗ FAILED'}`);
        
    } catch (error) {
        console.error('Test failed with error:', error.message);
    } finally {
        await browser.close();
    }
}

// Run the test
testCSS().catch(console.error);
