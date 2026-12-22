#include "../DrnasDocumentOpen.h"
#include "../DrnasDocumentSave.h"
#include <QApplication>
#include <QMenu>
#include <QToolBar>
#include <QToolButton>
#include <QActionGroup>
#include <memory>
#include <vector>
#include <QtTest>

class DocumentOpenTests : public QObject {
    Q_OBJECT
private slots:
    void routeStandardFolderButtonWithoutChangingRecentFiles() {
        QMainWindow window;
        QToolBar toolbar(&window);
        window.addToolBar(&toolbar);
        QAction openTarget(&window);
        QSignalSpy opened(&openTarget, &QAction::triggered);
        DrnasDocumentOpenRouter directRouter(&window, &openTarget);
        DrnasDocumentOpenRouter groupRouter(&window, &openTarget, {},
                                            QStringLiteral("Std_OpenGroup"));
        // Mirror FreeCAD RecentFilesAction: main QAction is owned by Gui::Action,
        // its child QActionGroup owns recent-file entries and has a distinct signal.
        QObject groupOwner(&window), openOwner(&window);
        QAction group(&groupOwner), direct(&openOwner);
        group.setObjectName(QStringLiteral("Std_OpenGroup"));
        direct.setObjectName(QStringLiteral("Std_Open"));
        group.setText(QStringLiteral("Open"));
        group.setShortcut(QKeySequence::Open);
        QActionGroup recentGroup(&groupOwner);
        QAction* recent = recentGroup.addAction(QStringLiteral("example.FCStd"));
        int nativeOpenCalls = 0, recentCalls = 0;
        QObject::connect(&group, &QAction::triggered, &groupOwner, [&] { ++nativeOpenCalls; });
        QObject::connect(&direct, &QAction::triggered, &openOwner, [&] { ++nativeOpenCalls; });
        QObject::connect(&recentGroup, &QActionGroup::triggered, &groupOwner,
                         [&](QAction* selected) {
            if (selected == recent) ++recentCalls;
        });
        QMenu menu(&toolbar);
        menu.addAction(recent);
        toolbar.addAction(&group);
        auto* button = qobject_cast<QToolButton*>(toolbar.widgetForAction(&group));
        QVERIFY(button);
        button->setMenu(&menu);
        button->setPopupMode(QToolButton::MenuButtonPopup);
        window.show();
        QCoreApplication::processEvents();

        QTest::mouseClick(button, Qt::LeftButton, Qt::NoModifier,
                          QPoint(2, button->height()/2));
        QCOMPARE(nativeOpenCalls, 0);
        QCOMPARE(opened.count(), 1);
        recent->trigger();
        QCOMPARE(recentCalls, 1);
        QCOMPARE(opened.count(), 1);
        QCOMPARE(nativeOpenCalls, 0);
        direct.trigger();
        QCOMPARE(opened.count(), 2);
        QCOMPARE(nativeOpenCalls, 0);
        QCOMPARE(group.shortcut(), QKeySequence(QKeySequence::Open));
        QCOMPARE(button->menu(), &menu);
        QCOMPARE(menu.actions().front(), recent);
        QCOMPARE(recent->actionGroup(), &recentGroup);
    }
    void routeStandardDiskButtonAndDropdown() {
        QMainWindow window;
        QToolBar toolbar(&window);
        window.addToolBar(&toolbar);
        QAction saveTarget(&window), asTarget(&window), copyTarget(&window);
        QSignalSpy saved(&saveTarget, &QAction::triggered);
        QSignalSpy savedAs(&asTarget, &QAction::triggered);
        QSignalSpy copied(&copyTarget, &QAction::triggered);
        std::vector<std::unique_ptr<DrnasDocumentActionRouter>> routers;
        // Use the production command list, not a separately hardcoded test list.
        for (const auto command : drnasSaveCommands) {
            QAction* target = command.copyOnly ? &copyTarget : command.saveAs ? &asTarget : &saveTarget;
            routers.emplace_back(std::make_unique<DrnasDocumentActionRouter>(
                &window, target, std::function<void(int)>{}, QString::fromLatin1(command.name)));
        }
        QObject groupOwner(&window), saveOwner(&window), asOwner(&window), copyOwner(&window);
        QAction group(&groupOwner), save(&saveOwner), saveAs(&asOwner), saveCopy(&copyOwner);
        group.setObjectName(QStringLiteral("Std_SaveGroup"));
        save.setObjectName(QStringLiteral("Std_Save"));
        saveAs.setObjectName(QStringLiteral("Std_SaveAs"));
        saveCopy.setObjectName(QStringLiteral("Std_SaveCopy"));
        group.setShortcut(QKeySequence::Save);
        int nativeCalls = 0;
        // FreeCAD's default GroupCommand invokes Std_Save directly, bypassing its child QAction.
        QObject::connect(&group, &QAction::triggered, &groupOwner, [&] { ++nativeCalls; });
        QObject::connect(&save, &QAction::triggered, &saveOwner, [&] { ++nativeCalls; });
        QObject::connect(&saveAs, &QAction::triggered, &asOwner, [&] { ++nativeCalls; });
        QObject::connect(&saveCopy, &QAction::triggered, &copyOwner, [&] { ++nativeCalls; });
        QMenu menu(&toolbar);
        menu.addActions({&save, &saveAs, &saveCopy});
        toolbar.addAction(&group);
        auto* button = qobject_cast<QToolButton*>(toolbar.widgetForAction(&group));
        QVERIFY(button);
        button->setMenu(&menu);
        button->setPopupMode(QToolButton::MenuButtonPopup);
        window.show();
        QCoreApplication::processEvents();
        QTest::mouseClick(button, Qt::LeftButton, Qt::NoModifier, QPoint(2, button->height()/2));
        QCOMPARE(nativeCalls, 0);
        QCOMPARE(saved.count(), 1);
        saveAs.trigger();
        saveCopy.trigger();
        QCOMPARE(savedAs.count(), 1);
        QCOMPARE(copied.count(), 1);
        group.trigger(); // shortcut dispatch invokes the same QAction
        QCOMPARE(saved.count(), 2);
        QCOMPARE(nativeCalls, 0);
        QCOMPARE(group.shortcut(), QKeySequence(QKeySequence::Save));
        QCOMPARE(button->menu(), &menu);
        QCoreApplication::processEvents();
        group.trigger();
        QCOMPARE(saved.count(), 3); // no duplicate handlers after rebuilding
    }
    void routeLateSaveAndSaveAsSeparatelyFromOpen() {
        QObject window;
        QAction saveTarget(&window), asTarget(&window), open(&window);
        DrnasDocumentActionRouter saveRouter(&window, &saveTarget, {}, QStringLiteral("Std_Save"));
        DrnasDocumentActionRouter asRouter(&window, &asTarget, {}, QStringLiteral("Std_SaveAs"));
        QObject owner(&window);
        QAction save(&owner), saveAs(&owner);
        save.setObjectName(QStringLiteral("Std_Save"));
        saveAs.setObjectName(QStringLiteral("Std_SaveAs"));
        open.setObjectName(QStringLiteral("Std_Open"));
        int oldCalls = 0;
        QObject::connect(&save, &QAction::triggered, &owner, [&] { ++oldCalls; });
        QObject::connect(&saveAs, &QAction::triggered, &owner, [&] { ++oldCalls; });
        QSignalSpy saved(&saveTarget, &QAction::triggered), savedAs(&asTarget, &QAction::triggered);
        QCoreApplication::processEvents();
        save.trigger();
        QCOMPARE(saved.count(), 1);
        QCOMPARE(savedAs.count(), 0);
        saveAs.trigger();
        QCOMPARE(savedAs.count(), 1);
        QCOMPARE(oldCalls, 0);
        QVERIFY(!open.property("drnasAndroidActionRouted").toBool());
    }
    void routeActionCreatedAfterRouterAndAfterWorkbenchRebuild() {
        QObject window;
        QAction target(&window);
        DrnasDocumentOpenRouter router(&window, &target);
        QSignalSpy androidCalls(&target, &QAction::triggered);
        int nativeCalls = 0;
        for (int generation = 0; generation < 2; ++generation) {
            auto* owner = new QObject(&window);
            auto* action = new QAction(owner);
            action->setObjectName(QStringLiteral("Std_Open"));
            QObject::connect(action, &QAction::triggered, owner, [&] { ++nativeCalls; });
            QToolBar bar;
            bar.addAction(action);
            QCoreApplication::processEvents();
            action->trigger();
            QCOMPARE(nativeCalls, 0);
            QCOMPARE(androidCalls.count(), generation + 1);
            delete owner;
        }
    }
    void routeFirstInputBeforeDeferredCallback() {
        QObject window;
        QAction target(&window);
        DrnasDocumentOpenRouter router(&window, &target);
        QObject owner(&window);
        QAction action(&owner);
        action.setObjectName(QStringLiteral("Std_Open"));
        int nativeCalls = 0;
        QObject::connect(&action, &QAction::triggered, &owner, [&] { ++nativeCalls; });
        QSignalSpy androidCalls(&target, &QAction::triggered);
        // Deliberately don't process the queued ChildAdded callback first.
        QEvent press(QEvent::MouseButtonPress);
        QCoreApplication::sendEvent(&window, &press);
        action.trigger();
        QCOMPARE(nativeCalls, 0);
        QCOMPARE(androidCalls.count(), 1);
    }
    void routeExistingActionOnce() {
        QObject window;
        QObject owner(&window);
        QAction action(&owner), other(&owner), target(&window);
        action.setObjectName(QStringLiteral("Std_Open"));
        action.setText(QStringLiteral("Open"));
        action.setShortcut(QKeySequence::Open);
        QMenu menu;
        QToolBar bar;
        menu.addAction(&action);
        bar.addAction(&action);
        int nativeCalls = 0, otherCalls = 0, androidCalls = 0;
        QObject::connect(&action, &QAction::triggered, &owner, [&] { ++nativeCalls; });
        QObject::connect(&other, &QAction::triggered, &owner, [&] { ++otherCalls; });
        QObject::connect(&target, &QAction::triggered, &window, [&] { ++androidCalls; });
        QSignalSpy observed(&action, &QAction::triggered);
        QCOMPARE(drnasRouteDocumentOpen(&window, &target), 1);
        QCOMPARE(drnasRouteDocumentOpen(&window, &target), 0);
        action.trigger();
        other.trigger();
        QCOMPARE(nativeCalls, 0);
        QCOMPARE(androidCalls, 1);
        QCOMPARE(otherCalls, 1);
        QCOMPARE(observed.count(), 1);
        QCOMPARE(action.shortcut(), QKeySequence(QKeySequence::Open));
        QCOMPARE(menu.actions().front(), &action);
        QCOMPARE(bar.actions().front(), &action);
        target.setEnabled(false);
        action.trigger();
        QCOMPARE(androidCalls, 1);
    }
};
QTEST_MAIN(DocumentOpenTests)
#include "document-open.moc"
